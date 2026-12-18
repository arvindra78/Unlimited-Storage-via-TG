/** @type {import('tailwindcss').Config} */
const scale = (h, s) => ({
    50: `hsl(${h}, ${s + 13}%, 97%)`, 100: `hsl(${h}, ${s + 8}%, 92%)`,
    200: `hsl(${h}, ${s + 6}%, 83%)`, 300: `hsl(${h}, ${s + 4}%, 70%)`,
    400: `hsl(${h}, ${s + 3}%, 60%)`, 500: `hsl(${h}, ${s}%, 55%)`,
    600: `hsl(${h}, ${s - 2}%, 48%)`, 700: `hsl(${h}, ${s - 4}%, 39%)`,
    800: `hsl(${h}, ${s - 7}%, 29%)`, 900: `hsl(${h}, ${s - 10}%, 19%)`,
});
module.exports = {
    content: ["./templates/**/*.html", "./static/js/**/*.js"],
    theme: {
        extend: {
            colors: { ag: { cyan: scale(190, 72), violet: scale(260, 72), blue: scale(215, 77) } },
            fontFamily: {
                sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
                mono: ['JetBrains Mono', 'Consolas', 'monospace']
            },
            animation: {
                'shimmer': 'shimmer 2s infinite linear',
                'float': 'float 6s ease-in-out infinite',
                'spin-slow': 'spin 3s linear infinite',
                'fade-in': 'fadeIn .45s ease-out both',
                'slide-up': 'slideUp .35s ease-out both',
                'blob': 'blob 18s ease-in-out infinite alternate',
            },
            keyframes: {
                shimmer: { '0%': { transform: 'translateX(-100%)' }, '100%': { transform: 'translateX(100%)' } },
                float: { '0%, 100%': { transform: 'translateY(0px)' }, '50%': { transform: 'translateY(-10px)' } },
                fadeIn: { '0%': { opacity: '0', transform: 'translateY(8px)' }, '100%': { opacity: '1', transform: 'translateY(0)' } },
                slideUp: { '0%': { opacity: '0', transform: 'translateY(16px)' }, '100%': { opacity: '1', transform: 'translateY(0)' } },
                blob: {
                    '0%': { transform: 'translate(0,0) scale(1)' },
                    '50%': { transform: 'translate(6%,-8%) scale(1.12)' },
                    '100%': { transform: 'translate(-6%,6%) scale(0.94)' }
                }
            },
            backdropBlur: { xs: '2px' }
        }
    },
    plugins: []
}
