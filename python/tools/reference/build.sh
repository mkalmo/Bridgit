#!/bin/sh
# Builds the reference tool against the pinned C# commit, using the .NET SDK image.
# Output goes to tools/reference/build/.
set -eu

COMMIT=ee9ade9
SDK_IMAGE=mcr.microsoft.com/dotnet/sdk:8.0

here=$(cd "$(dirname "$0")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

git -C "$repo" archive "$COMMIT" BridgeBidder | tar -x -C "$work"
mkdir "$work/reference"
cp "$here/Program.cs" "$here/Reference.csproj" "$work/reference/"

rm -rf "$here/build"
mkdir "$here/build"
docker run --rm --user "$(id -u):$(id -g)" \
    -e HOME=/tmp -e DOTNET_CLI_TELEMETRY_OPTOUT=1 -e DOTNET_NOLOGO=1 \
    -v "$work:/src" -v "$here/build:/out" \
    "$SDK_IMAGE" dotnet publish /src/reference/Reference.csproj -c Release -o /out
echo "$COMMIT" > "$here/build/COMMIT"
