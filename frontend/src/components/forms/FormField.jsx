const FormField = ({
    autoComplete,
    error,
    label,
    name,
    onChange,
    placeholder,
    required = false,
    type = "text",
    value,
}) => {
    return (
        <div className="form-field">
            <label htmlFor={name}>{label}</label>
            <input
                id={name}
                name={name}
                type={type}
                value={value}
                onChange={onChange}
                placeholder={placeholder}
                autoComplete={autoComplete}
                required={required}
                aria-invalid={Boolean(error)}
                aria-describedby={error ? `${name}-error` : undefined}
            />
            {error ? (
                <p className="field-error" id={`${name}-error`}>
                    {error}
                </p>
            ) : null}
        </div>
    );
};

export default FormField;
