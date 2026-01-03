/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        background: '#0a0a0a',
        foreground: '#ededed',
        card: '#1a1a1a',
        'card-foreground': '#ededed',
        primary: '#3b82f6',
        'primary-foreground': '#ffffff',
        secondary: '#27272a',
        'secondary-foreground': '#ededed',
        muted: '#27272a',
        'muted-foreground': '#a1a1aa',
        accent: '#27272a',
        'accent-foreground': '#ededed',
        destructive: '#ef4444',
        'destructive-foreground': '#ffffff',
        border: '#27272a',
        input: '#27272a',
        ring: '#3b82f6',
      },
    },
  },
  plugins: [],
};
