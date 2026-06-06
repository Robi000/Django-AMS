import { useAuth } from "@/hooks/useAuth";
import { isCommittee } from "@/utils/permissionUtils";
import { getCommitteePosition } from "@/utils/roleUtils";

export const useCommittee = () => {
    const { user } = useAuth();

    return {
        isCommittee: isCommittee(user),
        committeePosition: getCommitteePosition(user),
    };
};

export default useCommittee;
