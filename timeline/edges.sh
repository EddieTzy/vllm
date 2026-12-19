set -e
src=../original.mp4
for x in 0.08 0.33 1.2 2.7 4.8 7.7;do
ffmpeg -nostdin -v error -y -ss "$x" -i "$src" -map 0:v -c copy -t 1.55 edges/seek$x.mp4
done
ffmpeg -v error -y -i "$src" -map 0:v -c copy -t 1.75 edges/cut.mp4
ffmpeg -v error -y -i "$src" -map 0:v -c copy -movflags frag_keyframe+empty_moov edges/fragmented.mp4
ffmpeg -v error -y -i "$src" -map 0:v -c copy -output_ts_offset 2 edges/offset.mp4
ffmpeg -v error -y -i "$src" -map 0:v -vf "select='if(lt(t,3),not(mod(n,2)),not(mod(n,5)))'" -fps_mode vfr -c:v libx264 -threads 3 edges/vfr.mp4
ffmpeg -v error -y -i "$src" -map 0:v -c copy -use_editlist 0 edges/noedit.mp4
