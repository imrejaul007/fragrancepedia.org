#!/usr/bin/env bash
# Run on the existing production host after release-app.sh --promote.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
[[ "$(pwd -P)" == /opt/fragrancepedia ]] || { echo "Unexpected checkout" >&2; exit 1; }
case ${1:---preview} in
    --preview) args=() ;;
    --publish) args=(--apply) ;;
    *) echo "Use --preview or --publish" >&2; exit 2 ;;
esac
exec 9>"$(git rev-parse --git-dir)/fragrancepedia-release.lock"
flock -n 9 || { echo "Release in progress" >&2; exit 1; }
git diff --quiet HEAD --
revision=$(git rev-parse HEAD)
image=fragrancepedia-app:check-"$revision"
dc=(docker compose --project-name fragrancepedia -f "$PWD/compose.yaml")
app=$("${dc[@]}" ps -q app)
db=$("${dc[@]}" ps -q db)
for id in "$app" "$db"; do
    [[ "$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' "$id")" == "$PWD" ]]
    [[ "$(docker inspect -f '{{.State.Health.Status}}' "$id")" == healthy ]]
done
[[ $(docker inspect -f '{{.Image}}' "$app") == "$(docker image inspect -f '{{.Id}}' "$image")" ]]
[[ $(docker inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$app") == "$revision" ]]
override=$(mktemp)
trap 'rm -f "$override"' EXIT
printf 'services:\n  migrate:\n    image: "%s"\n' "$image" > "$override"
if (( ${#args[@]} )); then
    mkdir -p backups
    backup=$(mktemp "backups/pre-directory-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX.dump")
    "${dc[@]}" exec -T db pg_dump -U fragrancepedia -Fc fragrancepedia > "$backup"
    "${dc[@]}" exec -T db pg_restore --list < "$backup" >/dev/null
    echo "Checked database backup index $backup"
fi
[[ $("${dc[@]}" ps -q db) == "$db" && $("${dc[@]}" ps -q app) == "$app" && "$(git rev-parse HEAD)" == "$revision" ]]
"${dc[@]}" -f "$override" run --rm -T --no-deps --pull never migrate python scripts/business_release.py "${args[@]}"
if (( ${#args[@]} )); then
    python3 scripts/check_public_release.py --origin https://fragrancepedia.org --check-directory
fi
