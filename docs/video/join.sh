#!/bin/bash
# Puts the part on how it works into the film, before the six languages: join.sh old.mp4 inside.mp4 out.mp4
set -e
AT=102.0      # the last frame before it
BACK=102.1333 # where the film goes on, just before "And it answers"
ffmpeg -y -loglevel error -i "$1" -i "$2" -filter_complex "
[0:v]trim=0:$AT,setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[0:v]trim=$BACK,setpts=PTS-STARTPTS[c];[a][b][c]concat=n=3:v=1[v];
[0:a]atrim=0:$AT,asetpts=PTS-STARTPTS,afade=t=out:st=$(echo "$AT-0.25" | bc):d=0.25[x];[1:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.2,areverse,afade=t=in:d=0.25,areverse[y];[0:a]atrim=$BACK,asetpts=PTS-STARTPTS,afade=t=in:d=0.03[z];[x][y][z]concat=n=3:v=0:a=1[s]" \
  -map '[v]' -map '[s]' -c:v libx264 -preset veryfast -crf 26 -maxrate 5M -bufsize 10M -pix_fmt yuv420p -r 30 -c:a aac -b:a 160k -movflags +faststart "$3"
