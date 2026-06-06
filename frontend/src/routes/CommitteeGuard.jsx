import { useCommittee } from "@/hooks/useCommittee";
import ForbiddenPage from "@/pages/errors/ForbiddenPage";

const CommitteeGuard = ({ children, fallback = <ForbiddenPage /> }) => {
    const { isCommittee } = useCommittee();

    if (isCommittee) {
        return children;
    }

    return fallback;
};

export default CommitteeGuard;
