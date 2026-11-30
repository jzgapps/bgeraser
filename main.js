const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const http = require('http');

const URL_BASE = 'http://127.0.0.1:5000';
let mainWindow;
let serverProcess = null;

function checkHealth(cb) {
  const req = http.get(URL_BASE + '/health', (res) => {
    res.resume();
    cb(res.statusCode === 200);
  });
  req.on('error', () => cb(false));
  req.setTimeout(2000, () => { req.destroy(); cb(false); });
}

function startServer() {
  const opts = { cwd: __dirname, windowsHide: true };
  serverProcess = spawn('python', ['app.py'], opts);
  serverProcess.on('error', () => {
    // python no está en PATH, se intenta con el lanzador de Windows
    serverProcess = spawn('py', ['-3', 'app.py'], opts);
  });
  serverProcess.on('error', () => { /* sin Python, se informará en la ventana */ });
}

function showLoadError() {
  mainWindow.loadURL('data:text/html;charset=utf-8,' + encodeURIComponent(
    '<html><body style="font-family:sans-serif;padding:40px;background:#f8fafc">' +
    '<h2>No se pudo iniciar el servidor</h2>' +
    '<p>BG Eraser necesita <b>Python</b> con Flask instalado.</p>' +
    '<p>Verifica: <code>python --version</code> y <code>pip install flask withoutbg pillow opencv-python</code></p>' +
    '<p>O inicia el servidor manualmente con <b>start_server.bat</b> y reabre la app.</p>' +
    '</body></html>'));
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 800,
    minWidth: 1000,
    minHeight: 600,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js')
    },
    title: 'BG Eraser - Background Removal & Photo Retouching',
    show: false,
    backgroundColor: '#f8fafc'
  });

  mainWindow.loadURL(URL_BASE);
  mainWindow.once('ready-to-show', () => mainWindow.show());
  mainWindow.on('closed', () => { mainWindow = null; });
}

// IPC handlers
ipcMain.handle('ping', async () => 'pong');
ipcMain.handle('retouch-image', async () => ({ status: 'success' }));
ipcMain.handle('remove-background', async () => ({ status: 'success' }));

app.whenReady().then(() => {
  checkHealth((ok) => {
    if (ok) {
      createWindow();
      return;
    }
    startServer();
    // Se espera hasta ~20 s: la primera carga del modelo ONNX es lenta
    let tries = 40;
    const poll = setInterval(() => {
      checkHealth((ready) => {
        if (ready) {
          clearInterval(poll);
          createWindow();
        } else if (--tries <= 0) {
          clearInterval(poll);
          createWindow();
          setTimeout(showLoadError, 3000);
        }
      });
    }, 500);
  });

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

app.on('will-quit', () => {
  if (serverProcess) {
    try { serverProcess.kill(); } catch (e) { /* ya finalizado */ }
  }
});
