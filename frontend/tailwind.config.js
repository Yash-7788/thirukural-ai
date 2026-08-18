/** @type {import('tailwindcss').Config} */
// OWNER: GAYATRI
module.exports = {
  content: [
    './app/**/*.{ts,tsx}',
    './components/**/*.{ts,tsx}',
    './lib/**/*.{ts,tsx}',
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        primary: '#E8660A',    // saffron
        secondary: '#005F5F',  // teal
        background: '#FAFAF7',
        dark: '#0D1117',
      },
      fontFamily: {
        tamil: ['Noto Sans Tamil', 'sans-serif'],
        'tamil-serif': ['Noto Serif Tamil', 'serif'],
      },
      fontSize: {
        'kural-mobile': '22px',
        'kural-desktop': '28px',
      },
      lineHeight: {
        kural: '2.0',
      },
    },
  },
  plugins: [],
}
