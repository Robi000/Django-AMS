const ResponsiveTableWrapper = ({ children }) => {
    return (
        <div className="overflow-x-auto rounded-md border border-gray-200 bg-white">
            {children}
        </div>
    );
};

export default ResponsiveTableWrapper;
