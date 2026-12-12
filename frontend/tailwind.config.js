/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eef7f6',
          100: '#d5ebe8',
          600: '#0f766e',
          700: '#115e59',
          800: '#134e4a',
          900: '#0f3d3a',
        },
      },
    },
  },
  plugins: [],
}
