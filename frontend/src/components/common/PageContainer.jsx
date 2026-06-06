const PageContainer = ({ children, className = "" }) => {
    return (
        <div className={`mx-auto w-full max-w-screen-2xl ${className}`}>
            {children}
        </div>
    );
};

export default PageContainer;
