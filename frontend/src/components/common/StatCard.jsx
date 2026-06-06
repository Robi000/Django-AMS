const StatCard = ({ label, tone = "default", value }) => {
    const toneClass =
        {
            default: "border-gray-200",
            success: "border-green-200",
            warning: "border-amber-200",
            accent: "border-accent/40",
            primary: "border-primary/50",
        }[tone] ?? "border-gray-200";

    return (
        <div className={`rounded-md border bg-white p-4 shadow-sm ${toneClass}`}>
            <p className="text-sm text-gray-500">{label}</p>
            <p className="mt-2 text-2xl font-bold text-gray-900">{value}</p>
        </div>
    );
};

export default StatCard;
