const PageTitle = ({ eyebrow, subtitle, title }) => {
    return (
        <div>
            {eyebrow && (
                <p className="text-sm font-semibold text-accent">{eyebrow}</p>
            )}
            <h1 className="mt-1 text-2xl font-bold tracking-normal text-gray-900">
                {title}
            </h1>
            {subtitle && (
                <p className="mt-2 max-w-3xl text-sm leading-6 text-gray-600">
                    {subtitle}
                </p>
            )}
        </div>
    );
};

export default PageTitle;
