import { useCommittee } from "@/hooks/useCommittee";

const ShowForCommittee = ({ children, fallback = null }) => {
    const { isCommittee } = useCommittee();

    if (isCommittee) {
        return children;
    }

    return fallback;
};

export default ShowForCommittee;
