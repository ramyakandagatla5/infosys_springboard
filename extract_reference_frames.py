import os
import imageio.v3 as iio
from PIL import Image

video_path = r'c:\Users\Ramya\Downloads\1000165078.mp4'
out_dir = r'c:\Users\Ramya\OneDrive\Desktop\ai-career-companion\reference_frames'
os.makedirs(out_dir, exist_ok=True)

try:
    reader = iio.imiter(video_path)
    count = 0
    saved = 0
    # Save 1 frame every 150 frames (approx every 5 seconds)
    for frame in reader:
        if count % 150 == 0:
            img = Image.fromarray(frame)
            img.save(os.path.join(out_dir, f'frame_{saved:02d}.jpg'))
            saved += 1
            print(f'Saved frame_{saved:02d}.jpg')
            if saved >= 25:
                break
        count += 1
    print(f'Done! Saved {saved} frames.')
except Exception as e:
    print('Error:', e)
