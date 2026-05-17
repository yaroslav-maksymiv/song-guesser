"use client";

import type { ReactNode } from "react";
import { useEffect } from "react";

type PopupProps = {
  children?: ReactNode;
  isOpen: boolean;
  onClose: () => void;
};

export const Popup = ({ children, isOpen, onClose }: PopupProps) => {
  useEffect(() => {
    if (!isOpen) {
      return;
    }

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    return () => {
      document.body.style.overflow = previousOverflow;
    };
  }, [isOpen]);

  if (!isOpen) {
    return null;
  }

  return (
    <div className="popup-backdrop" role="presentation">
      <div className="popup-panel" role="dialog" aria-modal="true">
        <button
          className="popup-close"
          type="button"
          onClick={onClose}
          aria-label="Close popup"
        > 
          <span aria-hidden="true" />
        </button>
        {children}
      </div>
    </div>
  );
};
