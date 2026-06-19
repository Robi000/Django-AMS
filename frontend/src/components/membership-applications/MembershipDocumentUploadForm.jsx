import { useRef, useState } from "react";

const DOCUMENT_TYPE_OPTIONS = [
    { label: "ID Document", value: "id_document" },
    { label: "Certificate", value: "certificate" },
    { label: "Payment Proof", value: "payment_proof" },
    { label: "Recommendation Letter", value: "recommendation_letter" },
    { label: "Other", value: "other" },
];

const MembershipDocumentUploadForm = ({ applicationId, disabled, onUpload, uploading }) => {
    const [title, setTitle] = useState("");
    const [documentType, setDocumentType] = useState("id_document");
    const [description, setDescription] = useState("");
    const [file, setFile] = useState(null);
    const [error, setError] = useState("");
    const fileInputRef = useRef(null);

    const handleSubmit = async (event) => {
        event.preventDefault();
        setError("");

        if (!file) {
            setError("File is required.");
            return;
        }

        await onUpload({
            applicationId,
            description,
            documentType,
            file,
            title,
        });

        setTitle("");
        setDocumentType("id_document");
        setDescription("");
        setFile(null);

        if (fileInputRef.current) {
            fileInputRef.current.value = "";
        }
    };

    return (
        <form className="mem-app-upload-form" onSubmit={handleSubmit} noValidate>
            <div className="mem-app-upload-grid">
                <label className="mem-app-field">
                    <span>Document title</span>
                    <input
                        type="text"
                        value={title}
                        disabled={disabled || uploading}
                        onChange={(event) => setTitle(event.target.value)}
                        placeholder="Optional title"
                    />
                </label>

                <label className="mem-app-field">
                    <span>Document type</span>
                    <select
                        value={documentType}
                        disabled={disabled || uploading}
                        onChange={(event) => setDocumentType(event.target.value)}
                    >
                        {DOCUMENT_TYPE_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>
                                {option.label}
                            </option>
                        ))}
                    </select>
                </label>

                <label className="mem-app-field mem-app-upload-wide">
                    <span>Description</span>
                    <textarea
                        rows={3}
                        value={description}
                        disabled={disabled || uploading}
                        onChange={(event) => setDescription(event.target.value)}
                        placeholder="Optional description"
                    />
                </label>

                <label className="mem-app-field mem-app-upload-wide">
                    <span>File</span>
                    <input
                        ref={fileInputRef}
                        type="file"
                        required
                        accept=".pdf,.jpg,.jpeg,.png,.doc,.docx"
                        disabled={disabled || uploading}
                        onChange={(event) => {
                            setFile(event.target.files?.[0] ?? null);
                            setError("");
                        }}
                    />
                </label>
            </div>

            {error ? (
                <p className="mem-app-inline-error" role="alert">
                    {error}
                </p>
            ) : null}

            <div className="mem-app-form-actions">
                <button
                    className="mem-app-primary-button"
                    type="submit"
                    disabled={disabled || uploading || !file}
                >
                    {uploading ? "Uploading..." : "Upload Document"}
                </button>
            </div>
        </form>
    );
};

export default MembershipDocumentUploadForm;
