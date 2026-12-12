"""Fresh generated control, no input video. 160 frames, irregular 30/50/40/40 ms."""
import subprocess
import cv2
import numpy as np

rng = np.random.default_rng(42203)
base = rng.integers(25, 205, (360, 800, 3), dtype=np.uint8)
base = cv2.GaussianBlur(base, (5, 5), 1)
for x in range(16, 800, 48):
    cv2.line(base, (x, 0), (x, 359), (50, 60, 30), 3)
cmd = ['ffmpeg','-v','error','-f','rawvideo','-s','640x360','-pix_fmt','bgr24','-r','25',
       '-i','-', '-vf', "settb=1/1000,setpts='40*N-10*eq(mod(N,4),1)'",
       '-fps_mode','vfr','-enc_time_base','1:1000','-video_track_timescale','1000',
       '-c:v','libx264','-crf','12','-threads','1','-pix_fmt','yuv420p','VFR.mp4']
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as p:
    for i in range(160):
        x = min(140, max(0, 2*(i-75)))
        frame = base[:, x:x+640].copy()
        # Occluding post, moving patch, two isolated competing changes, flash and defocus.
        cv2.rectangle(frame,(310,80),(378,300),(70,30,40),-1)
        if 75 <= i <= 145:
            u = 92+7*(i-75)
            if u<298 or u>385:
                cv2.rectangle(frame,(u,180),(u+24,208),(30,245,246),-1)
        if i in (21, 34, 50, 60, 118):
            u = 100 if i in (21, 50) else 478
            cv2.rectangle(frame,(u,110),(u+28,144),(255,253,236),-1)
        if i in (130,131):
            frame[:] = 182
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    assert p.wait() == 0
