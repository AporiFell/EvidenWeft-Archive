#!/usr/bin/env bash
# Derive two separate 30-second engineering windows from the locked public M03.
set -euo pipefail
source_file=$(realpath "$1")
out=$(realpath -m "$2")
fps=${3:-10}
sha=37a2d7874f1f0a409b982c28f66f0e1f61e57c4577e66963dede137494de36f2
[[ $(sha256sum "$source_file" | cut -d' ' -f1) == "$sha" ]]
ffmpeg -nostdin -v error -y -filter_complex_threads 1 -i "$source_file" \
    -filter_complex "[0:v]fps=$fps,tpad=stop_mode=clone:stop_duration=2,trim=duration=30,setpts=PTS-STARTPTS,split[a][b];[a][b]concat=n=2:v=1:a=0[out]" \
    -map '[out]' -map_metadata -1 -an -c:v libx264 -threads 1 -x264-params threads=1:lookahead_threads=1 \
    -preset veryfast -crf 0 -pix_fmt yuv420p -video_track_timescale 1000 -fflags +bitexact -flags:v +bitexact "$out"
sha256sum "$out"
