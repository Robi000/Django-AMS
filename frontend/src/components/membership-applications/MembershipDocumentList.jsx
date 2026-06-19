const formatLabel = (value) => {
    if (!value) {
        return "Not available";
    }

    return String(value)
        .replace(/_/g, " ")
        .replace(/\b\w/g, (letter) => letter.toUpperCase());
};

const formatDate = (value) => {
    if (!value) {
        return "Not available";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return value;
    }

    return new Intl.DateTimeFormat(undefined, {
        day: "2-digit",
        month: "short",
        year: "numeric",
    }).format(date);
};

const getDocumentTitle = (document) =>
    document?.title ??
    document?.name ??
    document?.file_name ??
    document?.document_type ??
    "Supporting document";

const getDocumentUrl = (document) =>
    document?.file_url ?? document?.url ?? document?.file ?? "";

const MembershipDocumentList = ({
    deletingDocumentId,
    documents,
    loading,
    onDelete,
    readOnly,
}) => {
    if (loading && documents.length === 0) {
        return <p className="mem-app-muted">Loading documents...</p>;
    }

    if (documents.length === 0) {
        return (
            <p className="mem-app-muted">
                No supporting documents have been uploaded for this application yet.
            </p>
        );
    }

    return (
        <ul className="mem-app-document-list">
            {documents.map((document) => {
                const documentUrl = getDocumentUrl(document);

                return (
                    <li className="mem-app-document-item" key={document.id ?? documentUrl}>
                        <div className="mem-app-document-main">
                            <h3>{getDocumentTitle(document)}</h3>
                            <dl className="mem-app-document-meta">
                                <div>
                                    <dt>Type</dt>
                                    <dd>{formatLabel(document.document_type)}</dd>
                                </div>
                                <div>
                                    <dt>Uploaded</dt>
                                    <dd>
                                        {formatDate(
                                            document.uploaded_at ?? document.created_at
                                        )}
                                    </dd>
                                </div>
                            </dl>
                            {document.description ? (
                                <p className="mem-app-document-description">
                                    {document.description}
                                </p>
                            ) : null}
                        </div>
                        <div className="mem-app-document-actions">
                            {documentUrl ? (
                                <a
                                    className="mem-app-secondary-button"
                                    href={documentUrl}
                                    target="_blank"
                                    rel="noreferrer"
                                >
                                    Open Document
                                </a>
                            ) : null}
                            {document.id && !readOnly ? (
                                <button
                                    className="mem-app-secondary-button mem-app-danger-button"
                                    type="button"
                                    disabled={deletingDocumentId === document.id}
                                    onClick={() => onDelete(document)}
                                >
                                    {deletingDocumentId === document.id
                                        ? "Deleting..."
                                        : "Delete"}
                                </button>
                            ) : null}
                        </div>
                    </li>
                );
            })}
        </ul>
    );
};

export default MembershipDocumentList;
