import {
    selectAccessToken,
    selectAuth,
    selectCurrentUser,
    selectIsAuthenticated,
    selectRefreshToken,
} from "@/store/slices/authSlice";
import { getCommitteePosition, getUserRole } from "@/utils/roleUtils";

export {
    selectAccessToken,
    selectAuth,
    selectCurrentUser,
    selectIsAuthenticated,
    selectRefreshToken,
};

export const selectCurrentRole = (state) => getUserRole(selectCurrentUser(state));
export const selectCommitteePosition = (state) =>
    getCommitteePosition(selectCurrentUser(state));
