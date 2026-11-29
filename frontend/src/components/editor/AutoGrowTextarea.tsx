import {
  useLayoutEffect,
  useRef,
  type TextareaHTMLAttributes,
} from "react";

interface Props extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  value: string;
  // Past this height the text scrolls instead of growing the box.
  maxHeight?: number;
}

// A text box that wraps long lines and grows with its content.
export default function AutoGrowTextarea({
  value,
  maxHeight = 160,
  className = "",
  ...props
}: Props) {
  const ref = useRef<HTMLTextAreaElement>(null);

  // Measure again when the width changes, since that changes the wrapping.
  // A hidden box measures as zero, so it keeps its last height until shown.
  useLayoutEffect(() => {
    const input = ref.current;
    if (!input) return;
    const fit = () => {
      if (input.offsetWidth === 0) return;
      input.style.height = "auto";
      // scrollHeight leaves out the border, which the box's height includes.
      const border = input.offsetHeight - input.clientHeight;
      const height = input.scrollHeight + border;
      input.style.height = `${Math.min(height, maxHeight)}px`;
      input.style.overflowY = height > maxHeight ? "auto" : "hidden";
    };
    fit();
    let width = input.offsetWidth;
    const observer = new ResizeObserver(() => {
      if (input.offsetWidth === width) return;
      width = input.offsetWidth;
      fit();
    });
    observer.observe(input);
    return () => observer.disconnect();
  }, [value, maxHeight]);

  return (
    <textarea
      ref={ref}
      rows={1}
      value={value}
      className={`resize-none overflow-y-hidden break-words ${className}`}
      {...props}
    />
  );
}
