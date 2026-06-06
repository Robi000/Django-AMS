/** @type {import('tailwindcss').Config} */
export default {
    content: ["./index.html", "./src/**/*.{js,jsx}"],
    theme: {
        extend: {
            colors: {
                primary: "#D5AB61",
                accent: "#82ADD5",
                governance: "#255230",
                highlight: "#FFF2CC",
            },
        },
    },
    plugins: [],
};
