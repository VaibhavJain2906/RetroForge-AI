/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"IBM Plex Sans"', '-apple-system', 'BlinkMacSystemFont', '"Segoe UI"', 'Roboto', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', 'monospace'],
      },
      colors: {
        atelier: {
          canvas: '#171918',
          surface: '#232624',
          elevated: '#2C302D',
          hover: '#313633',
          border: '#323633',
          borderStrong: '#4A504C',
          text: '#E9E6DF',
          muted: '#A8A49B',
          dim: '#848078',
          accent: '#D6A76A',
          accentHover: '#E0B57D',
          success: '#789580',
          warning: '#D9A05B',
          error: '#E07A70',
        },
      },
    },
  },
  plugins: [],
}
