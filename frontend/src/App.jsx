import React, { useState, useEffect, useRef, useCallback } from 'react';
import './App.css';

// ─── Toast Notification System ────────────────────────────────────────────────
function ToastContainer({ toasts, onDismiss }) {
  return (
    <div style={{
      position: 'fixed',
      bottom: '1.5rem',
      right: '1.5rem',
      zIndex: 9999,
      display: 'flex',
      flexDirection: 'column',
      gap: '0.65rem',
      pointerEvents: 'none',
      maxWidth: 'calc(100vw - 3rem)'
    }}>
      {toasts.map(t => {
        const borderColor = t.type === 'error'
          ? 'rgba(239,68,68,0.5)'
          : t.type === 'success'
          ? 'rgba(16,185,129,0.5)'
          : 'rgba(0,245,212,0.4)';
        const bg = t.type === 'error'
          ? 'rgba(239,68,68,0.12)'
          : t.type === 'success'
          ? 'rgba(16,185,129,0.12)'
          : 'rgba(0,245,212,0.09)';
        const icon = t.type === 'error' ? '✗' : t.type === 'success' ? '✓' : 'ℹ';

        return (
          <div
            key={t.id}
            onClick={() => onDismiss(t.id)}
            style={{
              pointerEvents: 'all',
              cursor: 'pointer',
              minWidth: '300px',
              maxWidth: '540px',
              background: bg,
              border: `1px solid ${borderColor}`,
              borderLeft: `4px solid ${borderColor}`,
              borderRadius: '10px',
              padding: '0.8rem 1rem',
              backdropFilter: 'blur(20px)',
              WebkitBackdropFilter: 'blur(20px)',
              boxShadow: '0 8px 32px rgba(0,0,0,0.45)',
              display: 'flex',
              alignItems: 'flex-start',
              gap: '0.65rem',
              animation: 'toastIn 0.3s ease',
              fontSize: '0.875rem',
              lineHeight: '1.5',
              color: '#fff',
              wordBreak: 'break-word',
              overflowWrap: 'anywhere',
            }}
          >
            <span style={{ fontSize: '1rem', flexShrink: 0, marginTop: '2px' }}>
              {icon}
            </span>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div>{t.message}</div>
              <div style={{ fontSize: '0.72rem', color: 'rgba(255,255,255,0.35)', marginTop: '0.25rem' }}>
                Click to dismiss
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}


// Calculate Shannon entropy for a binary string
function calculateBinaryEntropy(binaryStr) {
  if (!binaryStr) return 0;
  const len = binaryStr.length;
  const count0 = (binaryStr.match(/0/g) || []).length;
  const count1 = (binaryStr.match(/1/g) || []).length;
  
  const p0 = count0 / len;
  const p1 = count1 / len;
  
  let ent = 0;
  if (p0 > 0) ent -= p0 * Math.log2(p0);
  if (p1 > 0) ent -= p1 * Math.log2(p1);
  
  return ent;
}

// Custom Canvas-based rolling line chart for visual velocity tracking
function VelocityChart({ data }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;
    
    // Clear / background
    ctx.fillStyle = '#0b0c10';
    ctx.fillRect(0, 0, w, h);

    // Draw grid lines
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.03)';
    ctx.lineWidth = 1;
    // Verticals
    for (let x = 0; x < w; x += 40) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    // Horizontals
    for (let y = 0; y < h; y += 25) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    if (data.length < 2) {
      ctx.fillStyle = 'rgba(255,255,255,0.15)';
      ctx.font = '12px Outfit';
      ctx.fillText('Waiting for stream data to populate chart...', 20, h / 2);
      return;
    }

    // Draw line chart
    ctx.strokeStyle = '#00f5d4';
    ctx.shadowColor = 'rgba(0, 245, 212, 0.5)';
    ctx.shadowBlur = 8;
    ctx.lineWidth = 2.5;
    ctx.beginPath();

    const maxVal = Math.max(...data, 1.0);
    const minVal = Math.min(...data, 0.0);
    const valRange = maxVal - minVal || 1;

    data.forEach((val, idx) => {
      const x = (idx / (data.length - 1)) * w;
      const y = h - ((val - minVal) / valRange) * (h - 24) - 12;
      if (idx === 0) {
        ctx.moveTo(x, y);
      } else {
        ctx.lineTo(x, y);
      }
    });
    ctx.stroke();
    
    // Reset shadow
    ctx.shadowBlur = 0;

    // Draw latest value text
    const latest = data[data.length - 1];
    ctx.fillStyle = '#00f5d4';
    ctx.font = '11px monospace';
    ctx.fillText(`Current Mean Velocity: ${latest.toFixed(4)}`, w - 180, 20);
  }, [data]);

  return (
    <div style={{ marginTop: '0.5rem', marginBottom: '1rem' }}>
      <canvas 
        ref={canvasRef} 
        width={650} 
        height={150} 
        style={{ 
          width: '100%', 
          height: '150px', 
          background: '#0b0c10', 
          borderRadius: '8px', 
          border: '1px solid rgba(255, 255, 255, 0.07)' 
        }}
      />
    </div>
  );
}

function App() {
  // ─── Toast state ──────────────────────────────────────────────────────────
  const [toasts, setToasts] = useState([]);
  const showToast = useCallback((message, type = 'info', duration = 4000) => {
    const id = Date.now() + Math.random();
    setToasts(prev => [...prev, { id, message, type }]);
    setTimeout(() => setToasts(prev => prev.filter(t => t.id !== id)), duration);
  }, []);
  const dismissToast = useCallback((id) => {
    setToasts(prev => prev.filter(t => t.id !== id));
  }, []);

  // Wizard Steps
  const [activeStep, setActiveStep] = useState('upload');

  // Video upload states
  const [videoFile, setVideoFile] = useState(null);
  const [uploadedFilename, setUploadedFilename] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);

  // Key generation states
  const [keyLength, setKeyLength] = useState(256);
  const [generationState, setGenerationState] = useState('idle'); // idle, running, complete, error
  const [errorMessage, setErrorMessage] = useState('');
  const [framesProcessed, setFramesProcessed] = useState(0);
  const [totalFrames, setTotalFrames] = useState(0);
  const [currentFrameB64, setCurrentFrameB64] = useState('');
  const [currentFlowB64, setCurrentFlowB64] = useState('');
  const [generatedKey, setGeneratedKey] = useState('');
  const [hexKey, setHexKey] = useState('');
  const [newestBit, setNewestBit] = useState('');
  const [velocityHistory, setVelocityHistory] = useState([]);

  // Steganography states
  const [coverB64, setCoverB64] = useState('');
  const [stegoB64, setStegoB64] = useState('');
  const [secretMessage, setSecretMessage] = useState('DTU CSE Lab: Secure Payload Embedded using Chaotic TRNG key.');
  const [isEmbedding, setIsEmbedding] = useState(false);
  const [metrics, setMetrics] = useState(null); 
  
  // Extraction states
  const [extractionKey, setExtractionKey] = useState('');
  const [isExtracting, setIsExtracting] = useState(false);
  const [extractedMessage, setExtractedMessage] = useState('');

  // NIST suite states
  const [nistResults, setNistResults] = useState(null);
  const [nistExpansion, setNistExpansion] = useState(null);
  const [isRunningNist, setIsRunningNist] = useState(false);

  // Production / FIPS key diagnostics states
  const [validationTab, setValidationTab] = useState('production');
  const [productionResults, setProductionResults] = useState(null);
  const [isRunningProduction, setIsRunningProduction] = useState(false);

  // Refs for EventSource & scrolling
  const eventSourceRef = useRef(null);
  const bitstreamEndRef = useRef(null);
  const bitstreamContainerRef = useRef(null);

  // Smart auto-scroll: only follow the bottom if user hasn't scrolled up
  useEffect(() => {
    const container = bitstreamContainerRef.current;
    if (!container) return;
    const threshold = 60; // px from bottom to consider "at bottom"
    const isAtBottom = container.scrollHeight - container.scrollTop - container.clientHeight < threshold;
    if (isAtBottom) {
      container.scrollTop = container.scrollHeight;
    }
  }, [generatedKey]);

  // Clean up EventSource on unmount
  useEffect(() => {
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, []);

  // Wizard Steps mapping
  const steps = [
    { id: 'upload', label: '1. Input Source Video', description: 'Upload raw bacterial motion data', enabled: true },
    { id: 'trng', label: '2. Live TRNG Generator', description: 'Stream optical flow & extract key bits', enabled: !!uploadedFilename },
    { id: 'nist', label: '3. Randomness Validation', description: 'FIPS 140-3 & NIST validation', enabled: !!generatedKey },
    { id: 'stego', label: '4. Steganography Lab', description: 'Embed & verify secure payloads', enabled: !!generatedKey }
  ];

  // Drag & Drop handlers
  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const file = e.dataTransfer.files[0];
      if (file.type.startsWith('video/')) {
        setVideoFile(file);
        handleUpload(file);
      }
    }
  };

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setVideoFile(file);
      handleUpload(file);
    }
  };

  // Upload video file
  const handleUpload = async (file) => {
    setIsUploading(true);
    setGenerationState('idle');
    setGeneratedKey('');
    setHexKey('');
    setNistResults(null);
    setNistExpansion(null);
    setProductionResults(null);
    setVelocityHistory([]);
    
    const formData = new FormData();
    formData.append('video', file);

    try {
      const res = await fetch('/api/upload', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      if (data.error) {
        showToast(`Upload error: ${data.error}`, 'error');
      } else {
        setUploadedFilename(data.filename);
        showToast('Video uploaded successfully!', 'success');
        // Automatically move to Step 2 once uploaded
        setActiveStep('trng');
      }
    } catch (err) {
      console.error(err);
      showToast('Failed to upload video to server', 'error');
    } finally {
      setIsUploading(false);
    }
  };

  // Start Server-Sent Events (SSE) key stream
  const startKeyGeneration = () => {
    if (!uploadedFilename) return;

    setGenerationState('running');
    setGeneratedKey('');
    setHexKey('');
    setFramesProcessed(0);
    setTotalFrames(0);
    setCurrentFrameB64('');
    setCurrentFlowB64('');
    setErrorMessage('');
    setNistResults(null);
    setNistExpansion(null);
    setProductionResults(null);
    setVelocityHistory([]);

    const url = `/api/stream-key?video=${uploadedFilename}&key_length=${keyLength}`;
    
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    const es = new EventSource(url);
    eventSourceRef.current = es;

    es.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === 'progress') {
          setCurrentFrameB64(msg.frame_b64);
          setCurrentFlowB64(msg.flow_b64);
          setFramesProcessed(msg.frame_index + 1);
          setTotalFrames(msg.total_frames);
          setGeneratedKey(msg.bits_revealed);
          setNewestBit(msg.bit);
          
          if (msg.mean_velocity !== undefined) {
            setVelocityHistory(prev => [...prev.slice(-80), msg.mean_velocity]);
          }
        } else if (msg.type === 'complete') {
          setGeneratedKey(msg.key);
          setHexKey(msg.hex_key);
          setExtractionKey(msg.key); 
          setGenerationState('complete');
          es.close();
          runProductionTests(msg.key);
        } else if (msg.type === 'error') {
          setErrorMessage(msg.message);
          setGenerationState('error');
          es.close();
        }
      } catch (err) {
        console.error('Failed to parse SSE data', err);
      }
    };

    es.addEventListener('close', () => {
      es.close();
    });

    es.onerror = (err) => {
      console.error('SSE Error', err);
      setErrorMessage('Communication error or connection dropped.');
      setGenerationState('error');
      es.close();
    };
  };

  // Generate a dynamic abstract mathematical plasma cover image locally
  const generateRandomAbstractCover = () => {
    const canvas = document.createElement('canvas');
    canvas.width = 512;
    canvas.height = 512;
    const ctx = canvas.getContext('2d');

    // Random math functions and parameters to make it completely unique each time
    const scale = Math.random() * 4 + 3.5;
    const shiftX = Math.random() * 80;
    const shiftY = Math.random() * 80;
    
    const imgData = ctx.createImageData(512, 512);
    const data = imgData.data;
    
    for (let y = 0; y < 512; y++) {
      for (let x = 0; x < 512; x++) {
        const nx = (x / 512) * scale + shiftX;
        const ny = (y / 512) * scale + shiftY;
        
        // Multi-layered sine/cosine noise functions
        let val = Math.sin(nx) + Math.cos(ny) + Math.sin(nx - ny) + Math.cos(Math.sqrt(nx*nx + ny*ny));
        val = (val + 4.0) / 8.0; // scale to [0.0, 1.0]
        
        const intensity = Math.min(255, Math.max(0, Math.floor(val * 255)));
        
        const idx = (y * 512 + x) * 4;
        data[idx] = intensity;     // R
        data[idx+1] = intensity;   // G
        data[idx+2] = intensity;   // B
        data[idx+3] = 255;         // A
      }
    }
    ctx.putImageData(imgData, 0, 0);

    // Apply high-frequency granular noise
    const finalData = ctx.getImageData(0, 0, 512, 512);
    const fd = finalData.data;
    for (let i = 0; i < fd.length; i += 4) {
      const noise = (Math.random() - 0.5) * 12;
      const val = Math.min(255, Math.max(0, fd[i] + noise));
      fd[i] = val;
      fd[i+1] = val;
      fd[i+2] = val;
    }
    ctx.putImageData(finalData, 0, 0);

    const b64 = canvas.toDataURL('image/png');
    setCoverB64(b64);
    setStegoB64('');
    setMetrics(null);
  };

  // Upload a custom cover image file
  const handleCoverUpload = (e) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      const reader = new FileReader();
      reader.onload = (event) => {
        setCoverB64(event.target.result);
        setStegoB64('');
        setMetrics(null);
      };
      reader.readAsDataURL(file);
    }
  };

  // Populate cover image on mount
  useEffect(() => {
    generateRandomAbstractCover();
  }, []);

  // Embed payload using key
  const handleEmbed = async () => {
    if (!coverB64 || !generatedKey || !secretMessage) return;
    setIsEmbedding(true);
    setStegoB64('');
    setMetrics(null);

    try {
      const resEmbed = await fetch('/api/stego/embed', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          cover_b64: coverB64,
          message: secretMessage,
          key: generatedKey
        })
      });
      const dataEmbed = await resEmbed.json();

      if (dataEmbed.error) {
        showToast(`Embedding failed: ${dataEmbed.error}`, 'error');
        return;
      }

      setStegoB64(dataEmbed.stego_b64);

      // Fetch quality metrics and difference/LSB maps
      const resMetrics = await fetch('/api/stego/quality', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          cover_b64: coverB64,
          stego_b64: dataEmbed.stego_b64
        })
      });
      const dataMetrics = await resMetrics.json();

      if (dataMetrics.error) {
        console.error('Metrics computation failed', dataMetrics.error);
        showToast('Quality metrics unavailable', 'error');
      } else {
        setMetrics(dataMetrics);
        showToast('Payload embedded successfully!', 'success');
      }
    } catch (err) {
      console.error(err);
      showToast('Embed request failed', 'error');
    } finally {
      setIsEmbedding(false);
    }
  };

  // Extract payload using key
  const handleExtract = async () => {
    if (!stegoB64 || !extractionKey) return;
    setIsExtracting(true);
    setExtractedMessage('');

    try {
      const res = await fetch('/api/stego/extract', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          stego_b64: stegoB64,
          key: extractionKey
        })
      });
      const data = await res.json();

      if (data.error) {
        showToast(`Extraction failed: ${data.error}`, 'error');
      } else {
        setExtractedMessage(data.message);
        showToast('Payload extracted successfully!', 'success');
      }
    } catch (err) {
      console.error(err);
      showToast('Extraction request failed', 'error');
    } finally {
      setIsExtracting(false);
    }
  };

  // Trigger Production / FIPS tests
  const runProductionTests = async (keyToTest) => {
    const key = keyToTest || generatedKey;
    if (!key) return;
    setIsRunningProduction(true);
    setProductionResults(null);

    try {
      const res = await fetch('/api/production-tests', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ key })
      });
      const data = await res.json();
      if (data.error) {
        showToast(`Production diagnostics error: ${data.error}`, 'error');
      }
      if (data.results) {
        setProductionResults(data.results);
      }
    } catch (err) {
      console.error(err);
      showToast('Production diagnostics request failed', 'error');
    } finally {
      setIsRunningProduction(false);
    }
  };

  // Trigger NIST tests
  const runNistSuite = async () => {
    if (!generatedKey) return;
    setIsRunningNist(true);
    setNistResults(null);
    setNistExpansion(null);

    try {
      const res = await fetch('/api/nist-tests', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ key: generatedKey })
      });
      const data = await res.json();
      if (data.error) {
        showToast(`NIST suite error: ${data.error}`, 'error');
      }
      if (data.expansion) {
        setNistExpansion(data.expansion);
      }
      if (data.results) {
        setNistResults(data.results);
        const passed = data.results.filter(r => r.pass === true).length;
        const total = data.results.filter(r => !r.error).length;
        showToast(`NIST complete: ${passed}/${total} runnable tests passed`, passed === total ? 'success' : 'info');
      }
    } catch (err) {
      console.error(err);
      showToast('NIST request failed — check console', 'error');
    } finally {
      setIsRunningNist(false);
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    showToast('Key copied to clipboard!', 'success', 2500);
  };

  return (
    <div className="app-container">
      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
      <header className="app-header">
        <h1>Chaotic Bacterial Motion TRNG & Stego Laboratory</h1>
        <p>Production pipeline simulating micro-cybernetic entropy and randomized LSB steganography</p>
      </header>

      {/* Step Progress Navigation Bar */}
      <nav className="tabs-nav" style={{ marginBottom: '2.5rem', border: 'none', justifyContent: 'center' }}>
        {steps.map((step) => (
          <button 
            key={step.id}
            className={`tab-btn ${activeStep === step.id ? 'active' : ''}`}
            onClick={() => setActiveStep(step.id)}
            disabled={!step.enabled}
            style={{ 
              padding: '0.75rem 1.5rem',
              borderRadius: '8px',
              background: activeStep === step.id ? 'rgba(0, 245, 212, 0.08)' : 'transparent',
              border: activeStep === step.id ? '1px solid rgba(0, 245, 212, 0.2)' : '1px solid transparent',
              cursor: step.enabled ? 'pointer' : 'not-allowed',
              opacity: step.enabled ? 1 : 0.45
            }}
          >
            <div style={{ fontWeight: 600, fontSize: '0.95rem' }}>{step.label}</div>
            <div style={{ fontSize: '0.7rem', opacity: 0.6, fontWeight: 'normal', marginTop: '0.15rem' }}>
              {step.description}
            </div>
          </button>
        ))}
      </nav>

      <div style={{ maxWidth: '1000px', margin: '0 auto' }}>
        
        {/* STEP 1: Video Input & Simulation */}
        {activeStep === 'upload' && (
          <section className="glass-panel">
            <h2 className="panel-title">1. Input Bacterial Source Video</h2>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '1.5rem' }}>
              Select a microscopic video capture representing bacterial motion. The Farneback optical flow engine will analyze the density transitions to derive high-entropy seeds.
            </p>

            <div className="form-group" style={{ marginBottom: '2rem' }}>
              <div 
                className={`dropzone ${dragActive ? 'drag-active' : ''}`}
                onDragEnter={handleDrag}
                onDragOver={handleDrag}
                onDragLeave={handleDrag}
                onDrop={handleDrop}
                style={{ padding: '4rem 2rem' }}
              >
                <div className="dropzone-icon" style={{ fontSize: '3.5rem' }}>📹</div>
                <div className="dropzone-text" style={{ fontSize: '1.1rem' }}>
                  {videoFile ? (
                    <span style={{ color: 'var(--primary)', fontWeight: 'bold' }}>{videoFile.name}</span>
                  ) : (
                    <>Drag and drop your bacterial video (.mp4) here, or <span>Browse</span></>
                  )}
                </div>
                <input 
                  type="file" 
                  accept="video/*" 
                  style={{ display: 'none' }} 
                  id="file-select-input" 
                  onChange={handleFileSelect}
                />
                <button 
                  type="button" 
                  className="btn btn-secondary"
                  style={{ width: 'auto', marginTop: '1rem' }}
                  onClick={() => document.getElementById('file-select-input').click()}
                  disabled={isUploading}
                >
                  Select Video File
                </button>
              </div>
              {isUploading && (
                <div style={{ textAlign: 'center', marginTop: '1.5rem', color: 'var(--primary)' }}>
                  <div className="stat-label">Uploading video payload...</div>
                </div>
              )}
            </div>

            {uploadedFilename && (
              <div className="stat-card" style={{ borderColor: 'var(--primary)', background: 'rgba(0, 245, 212, 0.05)', textAlign: 'center', padding: '1.5rem' }}>
                <div className="stat-label">Video Status</div>
                <div className="stat-value" style={{ color: '#fff', fontSize: '1.1rem', marginBottom: '0.5rem' }}>
                  Video successfully loaded on backend!
                </div>
                <button 
                  type="button" 
                  className="btn btn-primary" 
                  style={{ width: 'auto', marginTop: '0.5rem' }}
                  onClick={() => setActiveStep('trng')}
                >
                  Proceed to Step 2: Live TRNG
                </button>
              </div>
            )}
          </section>
        )}

        {/* STEP 2: Live TRNG processing */}
        {activeStep === 'trng' && (
          <section className="glass-panel">
            <h2 className="panel-title">
              2. Live TRNG Key Generator
              {generationState === 'running' && <span className="badge">PROCESSING</span>}
              {generationState === 'complete' && <span className="badge" style={{color: 'var(--success)', borderColor: 'rgba(16, 185, 129, 0.2)'}}>READY</span>}
            </h2>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 200px', gap: '1.5rem', marginBottom: '1.5rem' }}>
              <div className="form-group" style={{ margin: 0 }}>
                <label className="form-label">Desired Cryptographic Key Length</label>
                <select 
                  className="select-input"
                  value={keyLength}
                  onChange={(e) => setKeyLength(Number(e.target.value))}
                  disabled={generationState === 'running'}
                >
                  <option value={128}>128 Bits (AES-128 Strength)</option>
                  <option value={256}>256 Bits (Standard AES-256)</option>
                  <option value={512}>512 Bits (High-Security Signature)</option>
                  <option value={1024}>1024 Bits (Ultra-Entropy)</option>
                </select>
              </div>

              <button 
                type="button" 
                className="btn btn-primary"
                style={{ alignSelf: 'end' }}
                disabled={generationState === 'running'}
                onClick={startKeyGeneration}
              >
                {generationState === 'running' ? 'Processing...' : 'Run Generation'}
              </button>
            </div>

            {/* Live Visualizations */}
            <div className="visuals-container">
              <div className="visual-box">
                <div className="visual-box-title">Source Motion Frame (128x128)</div>
                <div className="visual-display">
                  {currentFrameB64 ? (
                    <img src={`data:image/jpeg;base64,${currentFrameB64}`} alt="Bacterial frame" />
                  ) : (
                    <div className="visual-display-placeholder">Waiting for stream...</div>
                  )}
                </div>
              </div>

              <div className="visual-box">
                <div className="visual-box-title">Optical Flow Heatmap (Farneback)</div>
                <div className="visual-display">
                  {currentFlowB64 ? (
                    <img src={`data:image/jpeg;base64,${currentFlowB64}`} alt="Flow magnitude" />
                  ) : (
                    <div className="visual-display-placeholder">Waiting for stream...</div>
                  )}
                </div>
              </div>
            </div>

            {/* Live Chart Visualizer */}
            <div className="form-group">
              <label className="form-label">Bacterial Chaos Waveform (Average Motion Velocity)</label>
              <VelocityChart data={velocityHistory} />
            </div>

            {generationState === 'running' && (
              <div className="progress-wrapper">
                <div className="progress-info">
                  <span>Analyzing Frame Velocity Fields</span>
                  <span>{framesProcessed} / {totalFrames - 1}</span>
                </div>
                <div className="progress-bar-container">
                  <div 
                    className="progress-bar-fill"
                    style={{ width: `${(framesProcessed / (totalFrames - 1)) * 100}%` }}
                  ></div>
                </div>
              </div>
            )}

            <div className="form-group">
              <label className="form-label">Streaming Binary Key Stream</label>
              <div className="bitstream-viewer" ref={bitstreamContainerRef}>
                {generatedKey}
                {generationState === 'running' && (
                  <span className="bitstream-bit-new">{newestBit}</span>
                )}
                {generatedKey.length === 0 && <span style={{color: 'rgba(255,255,255,0.1)'}}>Bits will populate dynamically here...</span>}
              </div>
            </div>

            <div className="stats-panel-grid">
              <div className="stat-card">
                <div className="stat-label">Processed Frames</div>
                <div className="stat-value">{framesProcessed}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Entropy Bits</div>
                <div className="stat-value stat-value-highlight">{generatedKey.length}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Target Bits</div>
                <div className="stat-value">{keyLength}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Entropy Score</div>
                <div className="stat-value">
                  {generatedKey ? calculateBinaryEntropy(generatedKey).toFixed(4) : '0.0000'}
                </div>
              </div>
            </div>

            {hexKey && (
              <div className="form-group" style={{ marginTop: '1.5rem' }}>
                <label className="form-label">Generated Hexadecimal Key Signature</label>
                <div className="copy-btn-wrapper">
                  <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{hexKey}</span>
                  <button type="button" className="copy-icon-btn" onClick={() => copyToClipboard(hexKey)}>Copy Key</button>
                </div>
                
                <div style={{ display: 'flex', gap: '1rem', marginTop: '1.25rem' }}>
                  <button 
                    type="button" 
                    className="btn btn-secondary"
                    onClick={() => setActiveStep('nist')}
                  >
                    Proceed to Step 3: NIST Validation
                  </button>
                  <button 
                    type="button" 
                    className="btn btn-accent"
                    onClick={() => setActiveStep('stego')}
                  >
                    Proceed to Step 4: Stego Lab
                  </button>
                </div>
              </div>
            )}

            {errorMessage && (
              <div className="stat-card" style={{borderColor: 'var(--danger)', marginTop: '1.5rem', background: 'rgba(239, 68, 68, 0.05)'}}>
                <div className="stat-label" style={{color: 'var(--danger)'}}>Processing Error</div>
                <div className="stat-value" style={{fontSize: '0.95rem', color: '#fff', fontWeight: 'normal'}}>{errorMessage}</div>
              </div>
            )}
          </section>
        )}

        {/* STEP 3: Randomness Validation */}
        {activeStep === 'nist' && (
          <section className="glass-panel">
            <h2 className="panel-title">3. Entropy & Randomness Validation Laboratory</h2>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '1.5rem' }}>
              Evaluate the quality of your key using continuous real-time production checks or the comprehensive NIST SP 800-22 suite.
            </p>

            {/* Diagnostic Sub-Tabs */}
            <div style={{
              display: 'flex',
              gap: '1rem',
              borderBottom: '1px solid rgba(255, 255, 255, 0.08)',
              paddingBottom: '0.75rem',
              marginBottom: '1.75rem'
            }}>
              <button
                type="button"
                onClick={() => setValidationTab('production')}
                style={{
                  background: 'none',
                  border: 'none',
                  color: validationTab === 'production' ? 'var(--primary)' : 'var(--text-muted)',
                  fontSize: '0.95rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  padding: '0.25rem 0.5rem',
                  borderBottom: validationTab === 'production' ? '2px solid var(--primary)' : '2px solid transparent',
                  transition: 'all 0.2s ease',
                  outline: 'none'
                }}
              >
                🛡️ FIPS 140-3 & ENT Diagnostics (Direct)
              </button>
              <button
                type="button"
                onClick={() => setValidationTab('nist')}
                style={{
                  background: 'none',
                  border: 'none',
                  color: validationTab === 'nist' ? 'var(--primary)' : 'var(--text-muted)',
                  fontSize: '0.95rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  padding: '0.25rem 0.5rem',
                  borderBottom: validationTab === 'nist' ? '2px solid var(--primary)' : '2px solid transparent',
                  transition: 'all 0.2s ease',
                  outline: 'none'
                }}
              >
                🔬 NIST SP 800-22 Suite (Expanded)
              </button>
            </div>

            {/* TAB 1: PRODUCTION DIAGNOSTICS & FIPS HEALTH */}
            {validationTab === 'production' && (
              <div>
                {isRunningProduction && (
                  <div style={{ textAlign: 'center', padding: '3rem 0' }}>
                    <div style={{
                      width: '28px', height: '28px', border: '3px solid var(--primary)',
                      borderTopColor: 'transparent', borderRadius: '50%',
                      animation: 'spin 0.8s linear infinite', display: 'inline-block',
                      marginBottom: '1rem'
                    }} />
                    <div style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>Executing FIPS Continuous Health checks...</div>
                  </div>
                )}

                {!isRunningProduction && !productionResults && (
                  <div style={{ textAlign: 'center', padding: '2rem 0' }}>
                    <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '1.25rem' }}>No diagnostics calculated yet.</p>
                    <button type="button" className="btn btn-primary" style={{ width: 'auto' }} onClick={() => runProductionTests()}>
                      Run Key Diagnostics
                    </button>
                  </div>
                )}

                {productionResults && (
                  <div>
                    {/* FIPS 140-3 Health Badge Indicators */}
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.75rem' }}>
                      <div className="stat-card" style={{
                        borderColor: productionResults.rct.pass ? 'rgba(16, 185, 129, 0.25)' : 'rgba(239, 68, 68, 0.25)',
                        background: productionResults.rct.pass ? 'rgba(16, 185, 129, 0.04)' : 'rgba(239, 68, 68, 0.04)',
                        display: 'flex', flexDirection: 'column', gap: '0.25rem'
                      }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'rgba(255,255,255,0.7)' }}>FIPS 140-3 RCT (Repetition Count)</span>
                          <span className={`badge-status ${productionResults.rct.pass ? 'pass' : 'fail'}`} style={{ margin: 0 }}>
                            {productionResults.rct.pass ? 'PASSED' : 'FAILED'}
                          </span>
                        </div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                          Detects sensor lock. Max run of identical bits: <strong style={{ color: '#fff' }}>{productionResults.rct.max_run}</strong> (Limit: &lt; {productionResults.rct.threshold})
                        </div>
                      </div>

                      <div className="stat-card" style={{
                        borderColor: productionResults.apt.pass ? 'rgba(16, 185, 129, 0.25)' : 'rgba(239, 68, 68, 0.25)',
                        background: productionResults.apt.pass ? 'rgba(16, 185, 129, 0.04)' : 'rgba(239, 68, 68, 0.04)',
                        display: 'flex', flexDirection: 'column', gap: '0.25rem'
                      }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'rgba(255,255,255,0.7)' }}>FIPS 140-3 APT (Adaptive Proportion)</span>
                          <span className={`badge-status ${productionResults.apt.pass ? 'pass' : 'fail'}`} style={{ margin: 0 }}>
                            {productionResults.apt.pass ? 'PASSED' : 'FAILED'}
                          </span>
                        </div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                          Detects source bias. Max occurrences of same bit: <strong style={{ color: '#fff' }}>{productionResults.apt.max_count}</strong> (Limit: &lt; {productionResults.apt.threshold} in {productionResults.apt.window_size}-bit window)
                        </div>
                      </div>
                    </div>

                    {/* Numerical Metrics Grid */}
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '1rem', marginBottom: '1.75rem' }}>
                      {/* Shannon Entropy */}
                      <div className="stat-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.4rem' }}>
                          <span>Shannon Entropy</span>
                          <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{productionResults.entropy.entropy.toFixed(5)} bits/bit</span>
                        </div>
                        <div style={{ height: '6px', background: 'rgba(255,255,255,0.06)', borderRadius: '99px', overflow: 'hidden', marginBottom: '0.4rem' }}>
                          <div style={{
                            height: '100%',
                            width: `${productionResults.entropy.entropy * 100}%`,
                            background: 'var(--primary-glow)',
                            borderRadius: '99px'
                          }} />
                        </div>
                        <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between' }}>
                          <span>Ideal: 1.00000</span>
                          <span style={{ color: productionResults.entropy.pass ? 'var(--success)' : 'var(--danger)' }}>
                            {productionResults.entropy.pass ? 'Pass' : 'Low Entropy'}
                          </span>
                        </div>
                      </div>

                      {/* Chi-Square p-value */}
                      <div className="stat-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.4rem' }}>
                          <span>Chi-Square p-value</span>
                          <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{productionResults.chi_square.p_value.toFixed(5)}</span>
                        </div>
                        <div style={{ height: '6px', background: 'rgba(255,255,255,0.06)', borderRadius: '99px', overflow: 'hidden', marginBottom: '0.4rem' }}>
                          <div style={{
                            height: '100%',
                            width: `${productionResults.chi_square.p_value * 100}%`,
                            background: 'var(--primary-glow)',
                            borderRadius: '99px'
                          }} />
                        </div>
                        <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between' }}>
                          <span>Ideal: &ge; 0.01000</span>
                          <span style={{ color: productionResults.chi_square.pass ? 'var(--success)' : 'var(--danger)' }}>
                            {productionResults.chi_square.pass ? 'Pass (Uniform)' : 'Biased'}
                          </span>
                        </div>
                      </div>

                      {/* Hamming Density */}
                      <div className="stat-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.4rem' }}>
                          <span>Hamming Density (1-bit ratio)</span>
                          <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{(productionResults.hamming.ratio * 100).toFixed(1)}%</span>
                        </div>
                        <div style={{ height: '6px', background: 'rgba(255,255,255,0.06)', borderRadius: '99px', overflow: 'hidden', marginBottom: '0.4rem' }}>
                          <div style={{
                            height: '100%',
                            width: `${productionResults.hamming.ratio * 100}%`,
                            background: 'var(--primary-glow)',
                            borderRadius: '99px'
                          }} />
                        </div>
                        <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between' }}>
                          <span>1s: {productionResults.hamming.ones} | 0s: {productionResults.hamming.zeros}</span>
                          <span style={{ color: productionResults.hamming.pass ? 'var(--success)' : 'var(--danger)' }}>
                            {productionResults.hamming.pass ? 'Pass (Balanced)' : 'Imbalanced'}
                          </span>
                        </div>
                      </div>

                      {/* Autocorrelation */}
                      <div className="stat-card">
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.4rem' }}>
                          <span>Serial Correlation (lag-1)</span>
                          <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{productionResults.correlation.correlation.toFixed(5)}</span>
                        </div>
                        {/* Autocorrelation bar (centered at 0, ranging from -1 to 1) */}
                        <div style={{ height: '6px', background: 'rgba(255,255,255,0.06)', borderRadius: '99px', position: 'relative', overflow: 'hidden', marginBottom: '0.4rem' }}>
                          <div style={{
                            height: '100%',
                            position: 'absolute',
                            left: productionResults.correlation.correlation >= 0 ? '50%' : `${50 + productionResults.correlation.correlation * 50}%`,
                            width: `${Math.abs(productionResults.correlation.correlation) * 50}%`,
                            background: 'var(--primary-glow)',
                            borderRadius: '99px'
                          }} />
                        </div>
                        <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between' }}>
                          <span>Ideal: 0.00000 (&plusmn;0.2)</span>
                          <span style={{ color: productionResults.correlation.pass ? 'var(--success)' : 'var(--danger)' }}>
                            {productionResults.correlation.pass ? 'Pass (Uncorrelated)' : 'Correlated'}
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Monte Carlo Section */}
                    <div style={{
                      background: 'rgba(255, 255, 255, 0.02)',
                      border: '1px solid rgba(255, 255, 255, 0.05)',
                      borderRadius: '12px',
                      padding: '1.25rem',
                      display: 'grid',
                      gridTemplateColumns: '200px 1fr',
                      gap: '1.5rem',
                      alignItems: 'center'
                    }}>
                      {/* SVG Plot */}
                      <div style={{
                        width: '200px',
                        height: '200px',
                        background: '#07080d',
                        borderRadius: '8px',
                        border: '1px solid rgba(255, 255, 255, 0.1)',
                        position: 'relative',
                        overflow: 'hidden'
                      }}>
                        <svg width="200" height="200" style={{ position: 'absolute', top: 0, left: 0 }}>
                          {/* Grid line quadrant */}
                          <line x1="0" y1="200" x2="200" y2="200" stroke="rgba(255,255,255,0.08)" strokeWidth="1" />
                          <line x1="0" y1="0" x2="0" y2="200" stroke="rgba(255,255,255,0.08)" strokeWidth="1" />
                          
                          {/* Circular quadrant arc */}
                          <path d="M 0 0 A 200 200 0 0 1 200 200 L 0 200 Z" fill="rgba(0, 245, 212, 0.02)" stroke="rgba(0, 245, 212, 0.25)" strokeWidth="1.5" />
                          
                          {/* Points */}
                          {productionResults.monte_carlo.points.map((p, idx) => (
                            <circle
                              key={idx}
                              cx={p.x * 200}
                              cy={(1 - p.y) * 200}
                              r="4"
                              fill={p.inside ? '#00f5d4' : '#ff4a5a'}
                              filter={p.inside ? 'drop-shadow(0 0 3px #00f5d4)' : 'drop-shadow(0 0 3px #ff4a5a)'}
                            />
                          ))}
                        </svg>
                      </div>

                      {/* Explanation and values */}
                      <div>
                        <h3 style={{ fontSize: '1rem', fontWeight: 600, color: '#fff', margin: '0 0 0.5rem 0' }}>Monte Carlo Pi Estimation</h3>
                        <p style={{ color: 'var(--text-muted)', fontSize: '0.82rem', lineHeight: '1.4', margin: '0 0 1rem 0' }}>
                          Pairs of bytes from the key are mapped as coordinates (x,y) on a grid. The proportion of points falling inside the quadrant arc estimates π: 
                          π ≈ 4 × (inside / total).
                        </p>
                        
                        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                          <div className="stat-card" style={{ padding: '0.75rem', background: 'rgba(0,0,0,0.2)' }}>
                            <div className="stat-label" style={{ fontSize: '0.7rem' }}>Pi Estimate</div>
                            <div className="stat-value" style={{ fontSize: '1.25rem', color: '#fff' }}>{productionResults.monte_carlo.pi_estimate.toFixed(4)}</div>
                          </div>
                          <div className="stat-card" style={{ padding: '0.75rem', background: 'rgba(0,0,0,0.2)' }}>
                            <div className="stat-label" style={{ fontSize: '0.7rem' }}>Estimation Error</div>
                            <div className="stat-value" style={{ fontSize: '1.25rem', color: productionResults.monte_carlo.error_percent <= 15 ? 'var(--success)' : 'var(--warning)' }}>
                              {productionResults.monte_carlo.error_percent.toFixed(2)}%
                            </div>
                          </div>
                        </div>
                        
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.75rem' }}>
                          Plotted points: <strong style={{ color: '#00f5d4' }}>{productionResults.monte_carlo.inside_count} inside</strong> / {productionResults.monte_carlo.total_points} total. (Shorter keys have fewer points, causing higher variance in the estimate).
                        </div>
                      </div>
                    </div>
                    
                    {/* Navigation footer */}
                    <div style={{ marginTop: '2rem', textAlign: 'right' }}>
                      <button 
                        type="button" 
                        className="btn btn-accent" 
                        style={{ width: 'auto' }}
                        onClick={() => setActiveStep('stego')}
                      >
                        Proceed to Step 4: Stego Lab
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* TAB 2: NIST SP 800-22 SUITE */}
            {validationTab === 'nist' && (
              <div>
                <button 
                  type="button" 
                  className="btn btn-primary"
                  style={{ marginBottom: '1.5rem', width: 'auto' }}
                  disabled={!generatedKey || isRunningNist}
                  onClick={runNistSuite}
                >
                  {isRunningNist ? (
                    <span style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <span style={{
                        width: '14px', height: '14px', border: '2px solid currentColor',
                        borderTopColor: 'transparent', borderRadius: '50%',
                        animation: 'spin 0.8s linear infinite', display: 'inline-block'
                      }} />
                      Running 16 tests in parallel...
                    </span>
                  ) : 'Execute Full NIST SP 800-22 Suite (Parallel)'}
                </button>

                {/* Expansion info banner */}
                {nistExpansion && (
                  <div style={{
                    display: 'flex', alignItems: 'center', gap: '0.75rem',
                    background: 'rgba(157, 78, 221, 0.08)',
                    border: '1px solid rgba(157, 78, 221, 0.25)',
                    borderRadius: '8px', padding: '0.75rem 1rem',
                    marginBottom: '1.5rem', fontSize: '0.85rem'
                  }}>
                    <span style={{ fontSize: '1.1rem' }}>⚡</span>
                    <div>
                      <span style={{ color: '#c084fc', fontWeight: 600 }}>Key Expansion Applied</span>
                      <span style={{ color: 'var(--text-muted)', marginLeft: '0.5rem' }}>
                        {nistExpansion.original_bits.toLocaleString()} key bits →{' '}
                        <span style={{ color: '#fff' }}>{nistExpansion.evaluated_bits.toLocaleString()} bits</span>
                        {' '}via {nistExpansion.method} for comprehensive NIST evaluation
                      </span>
                    </div>
                  </div>
                )}

                {/* Summary stats row */}
                {nistResults && (() => {
                  const passed = nistResults.filter(r => r.pass === true).length;
                  const failed = nistResults.filter(r => r.pass === false).length;
                  const errors = nistResults.filter(r => !!r.error).length;
                  const total = nistResults.length;
                  const passRate = passed / (passed + failed) * 100;
                  return (
                    <div style={{ marginBottom: '1.75rem' }}>
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '0.75rem', marginBottom: '1rem' }}>
                        <div className="stat-card" style={{ textAlign: 'center' }}>
                          <div className="stat-label">Total Tests</div>
                          <div className="stat-value">{total}</div>
                        </div>
                        <div className="stat-card" style={{ textAlign: 'center', borderColor: 'rgba(16,185,129,0.3)' }}>
                          <div className="stat-label">Passed</div>
                          <div className="stat-value" style={{ color: 'var(--success)' }}>{passed}</div>
                        </div>
                        <div className="stat-card" style={{ textAlign: 'center', borderColor: failed > 0 ? 'rgba(239,68,68,0.3)' : 'var(--border-color)' }}>
                          <div className="stat-label">Failed</div>
                          <div className="stat-value" style={{ color: failed > 0 ? 'var(--danger)' : 'var(--text-muted)' }}>{failed}</div>
                        </div>
                        <div className="stat-card" style={{ textAlign: 'center', borderColor: errors > 0 ? 'rgba(245,158,11,0.3)' : 'var(--border-color)' }}>
                          <div className="stat-label">Skipped</div>
                          <div className="stat-value" style={{ color: errors > 0 ? 'var(--warning)' : 'var(--text-muted)' }}>{errors}</div>
                        </div>
                      </div>
                      {/* Pass rate bar */}
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.4rem' }}>
                          <span>Pass Rate (runnable tests)</span>
                          <span style={{ color: passRate === 100 ? 'var(--success)' : passRate >= 70 ? 'var(--warning)' : 'var(--danger)', fontWeight: 600 }}>
                            {isNaN(passRate) ? 'N/A' : `${passRate.toFixed(1)}%`}
                          </span>
                        </div>
                        <div style={{ height: '8px', background: 'rgba(255,255,255,0.06)', borderRadius: '99px', overflow: 'hidden' }}>
                          <div style={{
                            height: '100%',
                            width: `${isNaN(passRate) ? 0 : passRate}%`,
                            background: passRate === 100
                              ? 'linear-gradient(90deg, var(--success), #34d399)'
                              : passRate >= 70
                              ? 'linear-gradient(90deg, var(--warning), #fcd34d)'
                              : 'linear-gradient(90deg, var(--danger), #f87171)',
                            borderRadius: '99px',
                            transition: 'width 0.8s ease'
                          }} />
                        </div>
                      </div>
                    </div>
                  );
                })()}

                {nistResults && (
                  <div className="scorecard-table-wrapper">
                    <table className="scorecard-table">
                      <thead>
                        <tr>
                          <th>#</th>
                          <th>NIST Test</th>
                          <th>P-Value(s)</th>
                          <th>Result</th>
                        </tr>
                      </thead>
                      <tbody>
                        {nistResults.map((test, index) => {
                          const hasPassed = test.pass;
                          const isErr = !!test.error;
                          
                          let statusText = 'Passed';
                          let badgeClass = 'pass';
                          if (isErr) {
                            statusText = 'Skipped';
                            badgeClass = 'error';
                          } else if (!hasPassed) {
                            statusText = 'Failed';
                            badgeClass = 'fail';
                          }

                          let pValText = '';
                          if (isErr) {
                            pValText = test.error;
                          } else if (test.p_value !== undefined) {
                            pValText = test.p_value.toFixed(6);
                          } else if (test.p_values) {
                            pValText = `${test.p_values.length} values · min: ${Math.min(...test.p_values).toFixed(4)}`;
                          } else if (test.p_value_1 !== undefined) {
                            pValText = `P₁=${test.p_value_1.toFixed(4)}  P₂=${test.p_value_2.toFixed(4)}`;
                          }

                          return (
                            <tr key={index} style={{ opacity: isErr ? 0.5 : 1 }}>
                              <td style={{ color: 'var(--text-muted)', fontSize: '0.75rem', width: '32px' }}>{index + 1}</td>
                              <td style={{ fontWeight: 500 }}>{test.name}</td>
                              <td style={{ fontFamily: 'JetBrains Mono', fontSize: '0.8rem', color: isErr ? 'var(--text-muted)' : '#fff' }}>{pValText}</td>
                              <td>
                                <span className={`badge-status ${badgeClass}`}>{statusText}</span>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                    
                    <div style={{ marginTop: '2rem', textAlign: 'right' }}>
                      <button 
                        type="button" 
                        className="btn btn-accent" 
                        style={{ width: 'auto' }}
                        onClick={() => setActiveStep('stego')}
                      >
                        Proceed to Step 4: Stego Lab
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </section>
        )}

        {/* STEP 4: Steganography Laboratory */}
        {activeStep === 'stego' && (
          <div className="stego-workspace">
            {/* Encoding Section */}
            <section className="glass-panel">
              <h2 className="panel-title">4. Steganography Payload Embedding</h2>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '1.5rem' }}>
                Embed a secret text payload into a cover image. The insertion coordinates are pseudo-randomly dispersed using a key seed taken from the generated bacterial TRNG.
              </p>

              <div className="stego-images-comparison" style={{ marginBottom: '1.5rem' }}>
                <div className="visual-box">
                  <div className="visual-box-title">Cover Image (512x512)</div>
                  <div className="visual-display">
                    {coverB64 ? (
                      <img src={coverB64} alt="Cover" />
                    ) : (
                      <div className="visual-display-placeholder">No Cover Image Loaded</div>
                    )}
                  </div>
                  
                  {/* Cover Options: Upload or Generate Random */}
                  <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem' }}>
                    <button 
                      type="button" 
                      className="btn btn-secondary btn-sm" 
                      style={{ fontSize: '0.8rem', padding: '0.4rem' }}
                      onClick={generateRandomAbstractCover}
                    >
                      Generate Random
                    </button>
                    <input 
                      type="file" 
                      accept="image/*" 
                      style={{ display: 'none' }} 
                      id="cover-upload-input" 
                      onChange={handleCoverUpload}
                    />
                    <button 
                      type="button" 
                      className="btn btn-secondary btn-sm" 
                      style={{ fontSize: '0.8rem', padding: '0.4rem' }}
                      onClick={() => document.getElementById('cover-upload-input').click()}
                    >
                      Upload Custom
                    </button>
                  </div>
                </div>

                <div className="visual-box">
                  <div className="visual-box-title">
                    Stego Image {metrics && <span style={{color: 'var(--primary)'}}>(Hover for Diff Map)</span>}
                  </div>
                  <div className="visual-display">
                    {stegoB64 ? (
                      <div className="interactive-image-container">
                        <img src={stegoB64} alt="Stego" />
                        {metrics && metrics.diff_b64 && (
                          <div className="hover-overlay-map">
                            <img src={metrics.diff_b64} alt="Diff Map" />
                            <div className="hover-badge-text">100% Normalized Diff Map</div>
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="visual-display-placeholder">
                        {isEmbedding ? 'Embedding message...' : 'No stego image generated yet'}
                      </div>
                    )}
                  </div>
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Secret Message Payload</label>
                <textarea 
                  className="textarea-input"
                  value={secretMessage}
                  onChange={(e) => setSecretMessage(e.target.value)}
                />
              </div>

              <button 
                type="button" 
                className="btn btn-accent"
                disabled={!coverB64 || !generatedKey || isEmbedding}
                onClick={handleEmbed}
              >
                {isEmbedding ? 'Embedding...' : 'Embed Payload using TRNG Key'}
              </button>

              {/* Quality Metrics scoreboard */}
              {metrics && (
                <div style={{ marginTop: '1.75rem', borderTop: '1px solid var(--border-color)', paddingTop: '1.5rem' }}>
                  <h3 className="panel-title" style={{ fontSize: '1.1rem', border: 'none', padding: 0 }}>Stego Quality Scorecard</h3>
                  <div className="stats-panel-grid" style={{ marginBottom: '1.5rem' }}>
                    <div className="stat-card">
                      <div className="stat-label">PSNR Score</div>
                      <div className="stat-value stat-value-highlight">
                        {typeof metrics.psnr === 'number' ? `${metrics.psnr.toFixed(2)} dB` : metrics.psnr}
                      </div>
                    </div>
                    <div className="stat-card">
                      <div className="stat-label">SSIM Index</div>
                      <div className="stat-value stat-value-highlight">{metrics.ssim.toFixed(5)}</div>
                    </div>
                    <div className="stat-card">
                      <div className="stat-label">Cover Entropy</div>
                      <div className="stat-value">{metrics.cover_entropy.toFixed(4)}</div>
                    </div>
                    <div className="stat-card">
                      <div className="stat-label">Stego Entropy</div>
                      <div className="stat-value">{metrics.stego_entropy.toFixed(4)}</div>
                    </div>
                  </div>

                  <div className="stego-images-comparison">
                    <div className="visual-box">
                      <div className="visual-box-title">LSB Plane: Cover Image</div>
                      <div className="visual-display">
                        {metrics.cover_lsb_b64 ? (
                          <img src={metrics.cover_lsb_b64} alt="Cover LSB" />
                        ) : (
                          <div className="visual-display-placeholder">Not Available</div>
                        )}
                      </div>
                    </div>
                    <div className="visual-box">
                      <div className="visual-box-title">LSB Plane: Stego Image</div>
                      <div className="visual-display">
                        {metrics.stego_lsb_b64 ? (
                          <img src={metrics.stego_lsb_b64} alt="Stego LSB" />
                        ) : (
                          <div className="visual-display-placeholder">Not Available</div>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </section>

            {/* Extraction Section */}
            <section className="glass-panel">
              <h2 className="panel-title">Payload Extraction (Decryption)</h2>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '1.5rem' }}>
                Verify message retrieval by entering the matching cryptographic TRNG key.
              </p>
              
              <div className="form-group">
                <label className="form-label">Extraction Key (Binary String)</label>
                <input 
                  type="text"
                  className="text-input"
                  value={extractionKey}
                  onChange={(e) => setExtractionKey(e.target.value)}
                  placeholder="Enter binary key"
                />
              </div>

              <button 
                type="button" 
                className="btn btn-secondary"
                disabled={!stegoB64 || !extractionKey || isExtracting}
                onClick={handleExtract}
              >
                {isExtracting ? 'Extracting...' : 'Extract Payload from Stego Image'}
              </button>

              {extractedMessage && (
                <div className="stat-card" style={{borderColor: 'var(--primary)', marginTop: '1.5rem', background: 'rgba(0, 245, 212, 0.05)'}}>
                  <div className="stat-label" style={{color: 'var(--primary)'}}>Decrypted Payload Message</div>
                  <div className="stat-value" style={{fontSize: '1.1rem', color: '#fff', fontWeight: 'normal'}}>{extractedMessage}</div>
                </div>
              )}
            </section>
          </div>
        )}

      </div>
    </div>
  );
}

export default App;
