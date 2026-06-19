import MembershipDocumentList from "@/components/membership-applications/MembershipDocumentList";
import MembershipDocumentUploadForm from "@/components/membership-applications/MembershipDocumentUploadForm";

const MembershipApplicationDocuments = ({
    applicationId,
    deletingDocumentId,
    documents,
    documentsError,
    documentsLoading,
    onDeleteDocument,
    onUploadDocument,
    readOnly,
    readOnlyMessage,
    uploadingDocument,
}) => {
    return (
        <section
            className="mem-app-documents"
            aria-labelledby="mem-app-documents-title"
        >
            <div className="mem-app-section-heading">
                <h2 id="mem-app-documents-title">Supporting Documents</h2>
                <p>
                    {readOnly
                        ? "Documents are available for review. This application is locked for changes."
                        : "Upload supporting files for this application. The server controls which documents you are allowed to manage."}
                </p>
            </div>

            {readOnly && readOnlyMessage ? (
                <p className="mem-app-inline-warning">{readOnlyMessage}</p>
            ) : null}

            {documentsError ? (
                <p className="mem-app-inline-error">{documentsError}</p>
            ) : null}

            <MembershipDocumentList
                deletingDocumentId={deletingDocumentId}
                documents={documents}
                loading={documentsLoading}
                onDelete={onDeleteDocument}
                readOnly={readOnly}
            />

            {!readOnly ? (
                <div className="mem-app-upload">
                    <h3>Upload Document</h3>
                    <MembershipDocumentUploadForm
                        applicationId={applicationId}
                        disabled={!applicationId}
                        onUpload={onUploadDocument}
                        uploading={uploadingDocument}
                    />
                </div>
            ) : null}
        </section>
    );
};

export default MembershipApplicationDocuments;
