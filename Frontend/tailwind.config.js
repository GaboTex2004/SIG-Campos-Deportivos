/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          '"SF Pro Text"',
          '-apple-system',
          'BlinkMacSystemFont',
          '"Segoe UI Variable Text"',
          '"Segoe UI"',
          'Inter',
          'system-ui',
          'sans-serif',
        ],
      },
      colors: {
        ink: '#05080D',
        mint: '#45E0BE',
        azure: '#6EA8FF',
        amber: '#FFB454',
        violet: '#B69BFF',
      },
      borderRadius: {
        '4xl': '28px',
      },
      boxShadow: {
        float: '0 24px 70px -24px rgba(0, 0, 0, 0.9), 0 2px 8px rgba(0, 0, 0, 0.35)',
      },
    },
  },
  plugins: [],
};
