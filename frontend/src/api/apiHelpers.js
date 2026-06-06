import {
    PAGINATION_DEFAULT_PAGE,
    PAGINATION_DEFAULT_PAGE_SIZE,
} from "@/constants/apiConstants";
import { cleanFilters } from "@/utils/filterUtils";

export const buildQueryParams = ({
    page = PAGINATION_DEFAULT_PAGE,
    pageSize = PAGINATION_DEFAULT_PAGE_SIZE,
    ordering,
    search,
    filters = {},
} = {}) =>
    cleanFilters({
        page,
        page_size: pageSize,
        ordering,
        search,
        ...filters,
    });

export const buildOrderingParam = ({ field, direction = "asc" }) => {
    if (!field) {
        return undefined;
    }

    return direction === "desc" ? `-${field}` : field;
};

export const buildDetailUrl = (baseUrl, id) => `${baseUrl}${id}/`;
