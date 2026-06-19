import UserDropdown from "@/components/dashboard/UserDropdown";
import useUiStore from "@/store/uiStore";

const Topbar = ({ title }) => {
    const openMobileSidebar = useUiStore((state) => state.openMobileSidebar);

    return (
        <header className="dashboard-topbar">
            <div className="topbar-left">
                <button
                    className="icon-button mobile-menu-button"
                    type="button"
                    aria-label="Open navigation"
                    onClick={openMobileSidebar}
                >
                    ☰
                </button>
                <h1 className="page-title">{title}</h1>
            </div>
            <div className="topbar-actions">
                <UserDropdown />
            </div>
        </header>
    );
};

export default Topbar;
