export const getPaginationState = (response = {}) => ({
    count: response.count || 0,
    next: response.next || null,
    previous: response.previous || null,
    results: response.results || [],
});

export const getPageCount = ({ count = 0, pageSize = 10 }) =>
    Math.ceil(count / pageSize);
