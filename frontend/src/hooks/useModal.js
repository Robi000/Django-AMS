import { useCallback, useState } from "react";

const useModal = (initialOpen = false) => {
    const [isOpen, setIsOpen] = useState(initialOpen);

    const open = useCallback(() => setIsOpen(true), []);
    const close = useCallback(() => setIsOpen(false), []);
    const toggle = useCallback(() => setIsOpen((current) => !current), []);

    return {
        isOpen,
        open,
        close,
        toggle,
    };
};

export default useModal;
