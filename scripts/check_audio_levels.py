import subprocess
import json

cmd = [
    "ffmpeg", "-i", "jobs/rough-cut-test-02/temp_base_v10_cinematic.mp4",
    "-filter_complex", "ebur128=peak=true",
    "-f", "null", "-"
]
res = subprocess.run(cmd, capture_output=True, text=True)
for line in res.stderr.splitlines():
    if any(k in line for k in ["Integrated loudness", "Loudness range", "True peak"]):
        print(line.strip())
