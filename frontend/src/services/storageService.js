const getStorage = () => {
    if (typeof window === "undefined") {
        return null;
    }

    return window.localStorage;
};

const storageService = {
    getItem(key) {
        return getStorage()?.getItem(key) ?? null;
    },
    setItem(key, value) {
        getStorage()?.setItem(key, value);
    },
    removeItem(key) {
        getStorage()?.removeItem(key);
    },
    getJson(key, fallback = null) {
        const value = this.getItem(key);

        if (!value) {
            return fallback;
        }

        try {
            return JSON.parse(value);
        } catch {
            this.removeItem(key);
            return fallback;
        }
    },
    setJson(key, value) {
        this.setItem(key, JSON.stringify(value));
    },
    clear() {
        getStorage()?.clear();
    },
};

export default storageService;
