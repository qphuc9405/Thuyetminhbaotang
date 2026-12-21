import { defineConfig } from 'vite';

// /mg/* -> backend museum-guide (kho tư liệu có trích nguồn, chatbot RAG, ảnh). Đổi địa chỉ bằng biến môi trường MG_API.
const MG_API = process.env.MG_API || 'http://127.0.0.1:8077';

export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom'],
          'icons-vendor': ['lucide-react'],
        },
      },
    },
  },
  server: {
    proxy: {
      '/mg': { target: MG_API, changeOrigin: true, rewrite: (p) => p.replace(/^\/mg/, '') },
    },
  },
  preview: {
    proxy: {
      '/mg': { target: MG_API, changeOrigin: true, rewrite: (p) => p.replace(/^\/mg/, '') },
    },
  },
});
