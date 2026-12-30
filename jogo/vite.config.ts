import { defineConfig } from 'vite'
import { regras, versao } from './ferramentas/versao.ts'

// base relativa: a pasta dist funciona em qualquer endereço
export default defineConfig({
  base: './',
  build: { chunkSizeWarningLimit: 2000, target: 'es2022' },
  define: { __VERSAO__: JSON.stringify(versao()), __REGRAS__: JSON.stringify(regras()) },
})
