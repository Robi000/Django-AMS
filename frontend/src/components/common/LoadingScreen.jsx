const LoadingScreen = ({ message = "Loading..." }) => {
    return (
        <main className="loading-screen" aria-live="polite">
            <div className="loading-mark" />
            <p>{message}</p>
        </main>
    );
};

export default LoadingScreen;
