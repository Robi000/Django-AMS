export const formatDate = (value) => {
    if (!value) {
        return "";
    }

    return new Intl.DateTimeFormat().format(new Date(value));
};
