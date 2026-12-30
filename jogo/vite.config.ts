import { defineConfig } from 'vite'

// base relativa: a pasta dist funciona em qualquer endereço
export default defineConfig({ base: './', build: { chunkSizeWarningLimit: 2000, target: 'es2022' } })
