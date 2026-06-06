const InputField = ({
    autoComplete,
    disabled = false,
    error,
    label,
    name,
    placeholder,
    register,
    type = "text",
}) => {
    const fieldId = `field-${name}`;

    return (
        <div className="mb-4">
            <label
                className="mb-1.5 block text-sm font-medium text-gray-700"
                htmlFor={fieldId}
            >
                {label}
            </label>

            <input
                id={fieldId}
                type={type}
                placeholder={placeholder}
                disabled={disabled}
                autoComplete={autoComplete}
                aria-invalid={Boolean(error)}
                aria-describedby={error ? `${fieldId}-error` : undefined}
                {...register(name)}
                className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-900 outline-none transition focus:border-[#82ADD5] focus:ring-2 focus:ring-[#82ADD5]/30 disabled:cursor-not-allowed disabled:bg-gray-100"
            />

            {error && (
                <p id={`${fieldId}-error`} className="mt-1 text-sm text-red-600">
                    {error.message}
                </p>
            )}
        </div>
    );
};

export default InputField;
