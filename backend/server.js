import express from 'express';
import cors from 'cors';
import multer from 'multer';
import { spawn } from 'child_process';
import path from 'path';
import { fileURLToPath } from 'url';
import fs from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = process.env.PORT || 5001;

app.use(cors());
app.use(express.json({ limit: '100mb' }));
app.use(express.urlencoded({ extended: true, limit: '100mb' }));

// Setup uploads folder
const uploadDir = path.join(__dirname, 'uploads');
if (!fs.existsSync(uploadDir)) {
  fs.mkdirSync(uploadDir, { recursive: true });
}

// Multer configuration for video upload
const storage = multer.diskStorage({
  destination: (req, file, cb) => {
    cb(null, uploadDir);
  },
  filename: (req, file, cb) => {
    const uniqueSuffix = Date.now() + '-' + Math.round(Math.random() * 1e9);
    cb(null, uniqueSuffix + path.extname(file.originalname));
  }
});

const upload = multer({ 
  storage: storage,
  limits: { fileSize: 100 * 1024 * 1024 } // 100MB video limit
});

// API Endpoint: Upload Video
app.post('/api/upload', upload.single('video'), (req, res) => {
  if (!req.file) {
    return res.status(400).json({ error: 'No video file uploaded' });
  }
  res.json({ filename: req.file.filename, path: req.file.path });
});

// API Endpoint: Live Stream Key (Server-Sent Events)
app.get('/api/stream-key', (req, res) => {
  const { video, key_length } = req.query;
  if (!video) {
    return res.status(400).json({ error: 'Missing video filename parameter' });
  }

  const videoPath = path.join(uploadDir, video);
  if (!fs.existsSync(videoPath)) {
    return res.status(404).json({ error: 'Video file not found' });
  }

  // Set SSE Headers
  res.writeHead(200, {
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
    'X-Accel-Buffering': 'no' // Prevent proxy caching
  });

  const kLen = key_length || '256';
  
  // Spawn Python video worker
  const pythonPath = 'python';
  const scriptPath = path.join(__dirname, 'process_video.py');
  
  console.log(`[Express] Spawning process_video.py for: ${video} (key_length=${kLen})`);
  const worker = spawn(pythonPath, [scriptPath, videoPath, kLen]);

  let stdoutData = '';

  worker.stdout.on('data', (chunk) => {
    stdoutData += chunk.toString();
    const lines = stdoutData.split('\n');
    // Save last incomplete line
    stdoutData = lines.pop();

    for (const line of lines) {
      if (line.trim()) {
        res.write(`data: ${line.trim()}\n\n`);
      }
    }
  });

  worker.stderr.on('data', (data) => {
    console.error(`[Python stderr] ${data}`);
  });

  worker.on('close', (code) => {
    console.log(`[Express] process_video.py worker exited with code ${code}`);
    if (stdoutData.trim()) {
      res.write(`data: ${stdoutData.trim()}\n\n`);
    }
    // Send standard close event
    res.write('event: close\ndata: stream ended\n\n');
    res.end();
  });

  req.on('close', () => {
    console.log('[Express] Client disconnected from SSE, killing Python child process...');
    worker.kill();
  });
});

// Helper to invoke stego_api.py in-memory via stdin/stdout JSON
function callPythonBridge(cmd, payload) {
  return new Promise((resolve, reject) => {
    const pythonPath = 'python';
    const bridgePath = path.join(__dirname, 'stego_api.py');
    const child = spawn(pythonPath, [bridgePath, cmd]);

    let output = '';
    let errorOutput = '';

    child.stdout.on('data', (data) => {
      output += data.toString();
    });

    child.stderr.on('data', (data) => {
      // Progress logs from Python go to stderr — log them but don't fail
      const msg = data.toString().trim();
      if (msg) console.log(`[${cmd.toUpperCase()} progress] ${msg}`);
      errorOutput += data.toString();
    });

    child.on('close', (code) => {
      const trimmed = output.trim();
      if (!trimmed) {
        // No stdout at all — treat stderr as the error message
        return reject(new Error(errorOutput.trim() || `Python process exited with code ${code} and produced no output`));
      }
      try {
        const json = JSON.parse(trimmed);
        // Always resolve with the full object; callers can inspect json.error themselves
        resolve(json);
      } catch (err) {
        reject(new Error(`Failed to parse bridge JSON: ${err.message}. Raw: ${trimmed.slice(0, 300)}`));
      }
    });

    // Write input JSON payload to stdin
    child.stdin.write(JSON.stringify(payload));
    child.stdin.end();
  });
}


// API Endpoint: Stego Embed
app.post('/api/stego/embed', async (req, res) => {
  try {
    const result = await callPythonBridge('embed', req.body);
    res.json(result);
  } catch (error) {
    console.error('[Embed Error]', error);
    res.status(500).json({ error: error.message });
  }
});

// API Endpoint: Stego Extract
app.post('/api/stego/extract', async (req, res) => {
  try {
    const result = await callPythonBridge('extract', req.body);
    res.json(result);
  } catch (error) {
    console.error('[Extract Error]', error);
    res.status(500).json({ error: error.message });
  }
});

// API Endpoint: NIST Randomness Tests
app.post('/api/nist-tests', async (req, res) => {
  try {
    const result = await callPythonBridge('nist', req.body);
    // Forward full result object — may contain { success, results } or { error }
    res.json(result);
  } catch (error) {
    console.error('[NIST Error]', error);
    res.status(500).json({ error: error.message });
  }
});

// API Endpoint: Production/FIPS Key Diagnostics
app.post('/api/production-tests', async (req, res) => {
  try {
    const result = await callPythonBridge('production', req.body);
    res.json(result);
  } catch (error) {
    console.error('[Production Tests Error]', error);
    res.status(500).json({ error: error.message });
  }
});


// API Endpoint: Quality Metrics, Visual Diff, and LSB Planes
app.post('/api/stego/quality', async (req, res) => {
  try {
    const result = await callPythonBridge('quality', req.body);
    res.json(result);
  } catch (error) {
    console.error('[Quality Error]', error);
    res.status(500).json({ error: error.message });
  }
});

app.listen(PORT, () => {
  console.log(`[Express] Backend server running on http://localhost:${PORT}`);
});
