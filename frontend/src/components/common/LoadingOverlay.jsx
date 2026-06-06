const LoadingOverlay = ({ label = "Loading..." }) => {
    return (
        <div className="absolute inset-0 z-10 flex items-center justify-center bg-white/80">
            <div className="rounded-md border border-gray-200 bg-white px-4 py-3 text-sm font-medium text-gray-700 shadow-sm">
                {label}
            </div>
        </div>
    );
};

export default LoadingOverlay;
