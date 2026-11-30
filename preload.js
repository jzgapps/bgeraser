const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electron', {
  ping: () => ipcRenderer.invoke('ping'),
  removeBackground: (imagePath) => ipcRenderer.invoke('remove-background', imagePath),
  retouchImage: (imagePath, brightness, contrast, saturation, shadows, highlights) =>
    ipcRenderer.invoke('retouch-image', imagePath, brightness, contrast, saturation, shadows, highlights)
});
