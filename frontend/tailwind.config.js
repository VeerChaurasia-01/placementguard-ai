/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#071529',
          900: '#0f2544',
          800: '#16325c',
          700: '#1e4276',
          600: '#275291',
        },
        brand: {
          50: '#eff6ff',
          100: '#dbeafe',
          200: '#bfdbfe',
          500: '#3b82f6',
          600: '#2563eb',
          700: '#1d4ed8',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      boxShadow: {
        card: '0 1px 3px rgba(15, 37, 68, 0.06), 0 4px 14px rgba(15, 37, 68, 0.04)',
        elevated: '0 10px 30px rgba(15, 37, 68, 0.09)',
      },
    },
  },
  plugins: [],
};
