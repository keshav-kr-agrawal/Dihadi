// Draws the film frame by frame into docs/dihadi.mp4. Serve the repository first: python -m http.server 8123
//   node docs/video/render.js [voice.wav]        PARTS=4 draws four stretches at once
const { chromium } = require('playwright'), { spawn, execFileSync } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const FPS = 30, OUT = path.join(__dirname, '..', 'dihadi.mp4'), voice = process.argv[2], PARTS = +process.env.PARTS || 4;
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'film'));
async function stretch(k) {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('pageerror', e => { console.error(e.message); process.exitCode = 1; });
  await p.goto('http://127.0.0.1:8123/docs/video/index.html?still');
  await p.evaluate(() => ready);
  const n = Math.round(await p.evaluate(() => total) / 1000 * FPS);
  const from = Math.round(n * k / PARTS), to = Math.round(n * (k + 1) / PARTS), file = path.join(tmp, `${k}.mp4`);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', FPS, '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-threads', '1', '-pix_fmt', 'yuv420p', file], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = from; i < to; i++) {
    await p.evaluate(t => new Promise(r => { seek(t); requestAnimationFrame(() => r()); }), i * 1000 / FPS);
    if (!ff.stdin.write(await p.screenshot({ type: 'jpeg', quality: 95 }))) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close(); return [file, n];
}
(async () => {
  const made = await Promise.all([...Array(PARTS).keys()].map(stretch)), list = path.join(tmp, 'list.txt');
  fs.writeFileSync(list, made.map(m => `file '${m[0]}'`).join('\n'));
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, ...(voice ? ['-i', voice, '-c:a', 'aac', '-b:a', '160k'] : []), '-c:v', 'copy', '-movflags', '+faststart', OUT]);
  fs.rmSync(tmp, { recursive: true }); console.log(`${made[0][1]} frames, ${made[0][1] / FPS} s`);
})();
