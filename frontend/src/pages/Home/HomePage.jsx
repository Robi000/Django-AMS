import { useEffect } from "react";

import CardContainer from "@/components/common/CardContainer";
import PageContainer from "@/components/common/PageContainer";
import PageTitle from "@/components/common/PageTitle";
import StatCard from "@/components/common/StatCard";
import { useGetProfileQuery } from "@/features/auth/api/authApi";
import { useAuth } from "@/features/auth/hooks/useAuth";

const HomePage = () => {
    const { isAuthenticated, setProfile, user } = useAuth();
    const { data: profile, isFetching } = useGetProfileQuery(undefined, {
        skip: !isAuthenticated,
    });

    useEffect(() => {
        if (profile) {
            setProfile(profile);
        }
    }, [profile, setProfile]);

    return (
        <PageContainer className="space-y-6">
            <PageTitle
                eyebrow="Governance Workspace"
                title="Dashboard"
                subtitle="A role-aware administrative shell for Environmental AMS operations."
            />

            <div className="grid gap-4 md:grid-cols-3">
                <StatCard label="Session" value={isFetching ? "Refreshing" : "Ready"} tone="accent" />
                <StatCard label="User" value={profile?.email ?? user?.email ?? "Signed in"} />
                <StatCard label="Access" value={user?.role ?? "User"} tone="primary" />
            </div>

            <CardContainer>
                <h2 className="text-lg font-semibold text-gray-900">
                    Administrative Portal
                </h2>
                <p className="mt-2 max-w-3xl text-sm leading-6 text-gray-600">
                    Navigation and page access are filtered by authenticated user
                    class, active committee assignment, finance governance role,
                    and future granular permissions. Backend permission denials
                    are still handled as the final authority.
                </p>
            </CardContainer>
        </PageContainer>
    );
};

export default HomePage;
