export const cleanFilters = (filters = {}) =>
    Object.fromEntries(
        Object.entries(filters).filter(([, value]) => {
            if (Array.isArray(value)) {
                return value.length > 0;
            }

            return value !== undefined && value !== null && value !== "";
        })
    );
