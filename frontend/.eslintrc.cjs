module.exports = {
    root: true,
    env: {
        browser: true,
        es2020: true,
    },
    extends: ["eslint:recommended", "plugin:react/recommended"],
    parserOptions: {
        ecmaVersion: "latest",
        sourceType: "module",
        ecmaFeatures: {
            jsx: true,
        },
    },
    settings: {
        react: {
            version: "detect",
        },
        "import/resolver": {
            alias: {
                map: [["@", "./src"]],
                extensions: [".js", ".jsx"],
            },
        },
    },
    plugins: ["react", "react-hooks"],
    rules: {
        "react/react-in-jsx-scope": "off",
        "react/prop-types": "off",
    },
};
