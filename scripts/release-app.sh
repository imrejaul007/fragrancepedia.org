#!/usr/bin/env bash
# Application-only rollout. Uses the existing Compose project and never runs migrations.
set -Eeuo pipefail
cd "$(dirname "$0")/.."
mode=${1:---preflight}
case "$mode" in
    --preflight|--promote) ;;
    *) echo "Use --preflight or --promote" >&2; exit 2 ;;
esac
root=$(pwd -P)
dc=(docker compose --project-name fragrancepedia --file "$root/compose.yaml")
exec 9>"$(git rev-parse --git-dir)/fragrancepedia-release.lock"
flock -n 9 || { echo "Another release is running" >&2; exit 1; }
git diff --quiet HEAD -- || { echo "Tracked files differ from HEAD" >&2; exit 1; }
revision=$(git rev-parse HEAD)
app=$("${dc[@]}" ps -q app)
db=$("${dc[@]}" ps -q db)
[[ -n "$app" && -n "$db" ]] || { echo "A running application and database are required" >&2; exit 1; }
for id in "$app" "$db"; do
    [[ $(docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' "$id") == "$root" ]] ||
        { echo "Existing project belongs to a different checkout" >&2; exit 1; }
    [[ $(docker inspect -f '{{.State.Health.Status}}' "$id") == healthy ]] ||
        { echo "Existing stack is not healthy" >&2; exit 1; }
done
old=$(docker inspect -f '{{.Image}}' "$app")
# Preserve the proxy network on promotion and rollback. The temporary app
# deliberately stays off the public edge network during preflight.
production=("${dc[@]}")
configs=$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project.config_files"}}' "$app")
if [[ "$configs" == "$root/compose.yaml,$root/compose.override.yaml" ]]; then
    [[ -f "$root/compose.override.yaml" ]] || { echo "Production override is missing" >&2; exit 1; }
    production+=(-f "$root/compose.override.yaml")
elif [[ "$mode" == --promote && "$configs" != "$root/compose.yaml" ]]; then
    echo "Review unrecognized production Compose files before switching" >&2
    exit 1
fi
if [[ "$mode" == --promote ]]; then
    "${production[@]}" config --format json | python3 -c 'import json,sys; app=json.load(sys.stdin)["services"]["app"]; sys.exit(int(app.get("image","fragrancepedia-app") not in ("fragrancepedia-app","fragrancepedia-app:latest")))' ||
        { echo "Review custom app image configuration before switching" >&2; exit 1; }
fi
switch_app() {
    docker tag "$1" fragrancepedia-app:latest &&
        "${production[@]}" up -d --wait --no-deps --no-build --pull never app
}
candidate=fragrancepedia-app:check-"$revision"
echo "Checking revision $revision against the existing database. Running app image $old"
# A tracked archive keeps local backups and configuration out of the build.
git archive --format=tar HEAD | docker build --label "org.opencontainers.image.revision=$revision" -t "$candidate" -
override=$(mktemp)
temporary=""
rollback=0
use_image() {
    printf 'services:\n  app:\n    image: "%s"\n  migrate:\n    image: "%s"\n' "$1" "$1" > "$override"
}
run=("${dc[@]}" -f "$override")
cleanup() {
    local status=$?
    trap - EXIT
    set +e
    if [[ -n "$temporary" ]]; then docker rm -f "$temporary" >/dev/null; fi
    if [[ "$rollback" == 1 ]]; then
        echo "Reverting to the retained application image" >&2
        switch_app "$previous" ||
            echo "Rollback failed. Inspect the application service immediately." >&2
    fi
    rm -f "$override"
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
use_image "$candidate"
"${run[@]}" run --rm -T --no-deps --pull never migrate python scripts/verify_database.py
# Compose run does not publish service ports. Check through container loopback.
temporary=$("${run[@]}" run -d --no-deps --pull never app)
for attempt in {1..25}; do
    if docker exec "$temporary" python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8080/healthz",timeout=3)' 2>/dev/null; then break; fi
    sleep 1
done
docker exec "$temporary" python scripts/check_public_release.py --origin http://127.0.0.1:8080
docker rm -f "$temporary" >/dev/null
temporary=""
if [[ "$mode" == --preflight ]]; then
    echo "Candidate passed. Existing app unchanged."
    exit 0
fi
[[ $(git rev-parse HEAD) == "$revision" && $("${dc[@]}" ps -q app) == "$app" && $("${dc[@]}" ps -q db) == "$db" ]]
previous=fragrancepedia-app:rollback-"${old#sha256:}"
docker tag "$old" "$previous"
echo "Retained previous image as $previous"
rollback=1
switch_app "$candidate"
[[ $(docker inspect -f '{{.Image}}' "$("${production[@]}" ps -q app)") == $(docker image inspect -f '{{.Id}}' "$candidate") ]]
"${production[@]}" exec -T app python scripts/check_public_release.py --origin http://127.0.0.1:8080
python3 scripts/check_public_release.py --origin https://fragrancepedia.org
[[ $("${dc[@]}" ps -q db) == "$db" ]]
rollback=0
echo "Verified revision $revision on the public origin"
