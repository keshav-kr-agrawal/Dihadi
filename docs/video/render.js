// Draws the film frame by frame into docs/dihadi.mp4. Serve the repository first: python -m http.server 8123
//   node docs/video/render.js [voice.wav]
const { chromium } = require('playwright'), { spawn } = require('child_process'), path = require('path');
const FPS = 30, OUT = path.join(__dirname, '..', 'dihadi.mp4'), voice = process.argv[2];
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('pageerror', e => { console.error(e.message); process.exitCode = 1; });
  await p.goto('http://127.0.0.1:8123/docs/video/index.html?still');
  await p.evaluate(() => ready);
  const n = Math.round(await p.evaluate(() => total) / 1000 * FPS);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', FPS, '-c:v', 'mjpeg', '-i', '-', ...(voice ? ['-i', voice, '-c:a', 'aac', '-b:a', '160k'] : []),
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0; i < n; i++) {
    await p.evaluate(t => new Promise(r => { seek(t); requestAnimationFrame(() => r()); }), i * 1000 / FPS);
    if (!ff.stdin.write(await p.screenshot({ type: 'jpeg', quality: 95 }))) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close(); console.log(`${n} frames, ${n / FPS} s`);
})();
