import useAuthStore from "@/store/authStore";

const getDisplayName = (user) => {
    const fullName = [user?.first_name, user?.last_name]
        .filter(Boolean)
        .join(" ");

    return fullName || user?.email || "";
};

const DashboardHome = () => {
    const user = useAuthStore((state) => state.user);
    const summary = [
        ["Name", getDisplayName(user)],
        ["Email", user?.email],
        ["Membership Status", user?.membership_status],
        ["Membership Type", user?.membership_type_label ?? user?.membership_type],
        ["Member Number", user?.member_number],
    ].filter(([, value]) => value !== null && value !== undefined && value !== "");

    return (
        <section className="dashboard-page" aria-labelledby="dashboard-title">
            <div className="page-panel">
                <p className="page-kicker">Secure workspace</p>
                <h1 id="dashboard-title">
                    Welcome to Association Management System
                </h1>
                <p>You have successfully logged in.</p>
            </div>

            {summary.length > 0 ? (
                <div className="page-panel">
                    <h2>User Summary</h2>
                    <dl className="summary-card">
                        {summary.map(([label, value]) => (
                            <div className="summary-row" key={label}>
                                <dt>{label}</dt>
                                <dd>
                                    {label === "Membership Status" ? (
                                        <span className="status-badge">{value}</span>
                                    ) : (
                                        value
                                    )}
                                </dd>
                            </div>
                        ))}
                    </dl>
                </div>
            ) : null}
        </section>
    );
};

export default DashboardHome;
