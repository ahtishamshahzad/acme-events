import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // A fixed, uncommon port: 5173 (Vite's default) is often taken by other projects.
    // strictPort makes Vite fail loudly instead of silently picking another port.
    port: 5180,
    strictPort: true,
    // Dev proxy: the browser only ever talks to localhost:5180. Requests to /api/* are
    // forwarded by Vite to FastAPI (with the /api prefix removed), so the browser sees
    // one origin and no CORS preflight is needed during development.
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
