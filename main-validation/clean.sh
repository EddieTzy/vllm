set -eu
L=q3vl-profile/latest
for n in {1..150}; do
    if test "$(grep -c '^GROUP' "$L/resultB.log")" = 8 && ! sudo docker inspect qvlmain >/dev/null 2>&1 && grep -q 'passed' "$L/sampling.log"; then break;fi
    sleep 2
done
test "$(grep -c '^GROUP' "$L/resultB.log")" = 8
grep -q 'passed' "$L/sampling.log"
mkdir -p "$L/clean"
for arm in B A;do
    ARM=$arm bash "$L/launchclean" &
    pid=$!
    for n in {1..240};do
        if grep -qs 'Application startup complete' "$L/clean/server$arm.log";then break;fi
        if ! kill -0 "$pid" 2>/dev/null;then tail -c580 "$L/clean/server$arm.log";exit 2;fi
        sleep 1
    done
    sudo docker exec qvlclean bash -c 'cd /study/latest/pkg; sha256sum vllm/multimodal/video_decoders/opencv.py; python -c "import vllm;print(vllm.__version__,vllm.__file__)"' >"$L/clean/version$arm"
    sudo docker exec qvlclean python -u /study/latest/client.py >"$L/clean/result$arm.log" 2>&1
    sudo docker stop -t 25 qvlclean
    wait "$pid" || true
    test "$(grep -c '^REQ ' "$L/clean/result$arm.log")" = 218
done
