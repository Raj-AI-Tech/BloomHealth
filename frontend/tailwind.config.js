/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          primary: '#9fe870',
          active: '#cdffad',
          neutral: '#c5edab',
          pale: '#e2f6d5',
        },
        ink: {
          DEFAULT: '#0e0f0c',
          deep: '#163300',
          body: '#454745',
          mute: '#868685',
        },
        canvas: {
          DEFAULT: '#ffffff',
          soft: '#e8ebe6',
        },
        semantic: {
          positive: '#2ead4b',
          'positive-deep': '#054d28',
          warning: '#ffd11a',
          'warning-deep': '#b86700',
          'warning-content': '#4a3b1c',
          negative: '#d03238',
          'negative-deep': '#a72027',
          'negative-bg': '#320707',
          orange: '#ffc091',
          cyan: '#38c8ff',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
      borderRadius: {
        xl: '12px',
        '2xl': '16px',
        '3xl': '24px',
      },
    },
  },
  plugins: [],
};
