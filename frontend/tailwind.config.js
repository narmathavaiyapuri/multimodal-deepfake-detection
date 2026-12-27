/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          50: '#f0f4fa',
          100: '#dce5f2',
          700: '#1e3a5f',
          800: '#162a45',
          900: '#0f172a',
          950: '#0a0f1c',
        },
        charcoal: {
          600: '#334155',
          700: '#2b3a4e',
          800: '#1e293b',
          900: '#151d29',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'Segoe UI', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
