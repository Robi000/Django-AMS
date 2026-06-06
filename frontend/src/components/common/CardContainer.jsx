const CardContainer = ({ children, className = "" }) => {
    return (
        <section className={`rounded-md border border-gray-200 bg-white p-5 shadow-sm ${className}`}>
            {children}
        </section>
    );
};

export default CardContainer;
