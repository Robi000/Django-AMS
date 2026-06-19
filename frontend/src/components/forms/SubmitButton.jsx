const SubmitButton = ({ children, isLoading, loadingText }) => {
    return (
        <button className="primary-button" type="submit" disabled={isLoading}>
            {isLoading ? loadingText : children}
        </button>
    );
};

export default SubmitButton;
