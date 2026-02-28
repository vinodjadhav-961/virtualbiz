/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        obsidian: {
          950: '#030508',
          900: '#080d14',
          800: '#0d1520',
          700: '#14202f',
          600: '#1c2d42',
          500: '#243856',
        },
        volt: {
          400: '#c8ff47',
          500: '#b8f030',
          600: '#9ed420',
        },
        ice: {
          400: '#a8d8ff',
          500: '#7bbfff',
          600: '#4da3ff',
        },
        ember: {
          400: '#ff8547',
          500: '#ff6b24',
          600: '#e55510',
        },
        jade: {
          400: '#4dffa0',
          500: '#23e87a',
          600: '#0dcb5e',
        },
      },
      fontFamily: {
        display: ['"Space Mono"', 'monospace'],
        sans: ['"DM Sans"', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      boxShadow: {
        'volt': '0 0 20px rgba(200, 255, 71, 0.15), 0 0 60px rgba(200, 255, 71, 0.05)',
        'ice': '0 0 20px rgba(123, 191, 255, 0.15)',
        'ember': '0 0 20px rgba(255, 107, 36, 0.2)',
        'panel': '0 1px 0 rgba(255,255,255,0.04), inset 0 1px 0 rgba(255,255,255,0.03)',
      },
      animation: {
        'pulse-volt': 'pulse-volt 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'slide-up': 'slide-up 0.4s cubic-bezier(0.16, 1, 0.3, 1)',
        'fade-in': 'fade-in 0.3s ease-out',
        'scan': 'scan 3s linear infinite',
        'blink': 'blink 1.2s step-end infinite',
      },
      keyframes: {
        'pulse-volt': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.4' },
        },
        'slide-up': {
          '0%': { opacity: '0', transform: 'translateY(16px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        'fade-in': {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        'scan': {
          '0%': { transform: 'translateY(-100%)' },
          '100%': { transform: 'translateY(400%)' },
        },
        'blink': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0' },
        },
      },
    },
  },
  plugins: [],
}
