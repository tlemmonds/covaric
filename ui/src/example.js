// A ready-to-run sample model (PICT-style text) shown on first load.
export const EXAMPLE_MODEL = `# Parameters: "Name: v1, v2, ..."
OS:       Windows, macOS, Linux
Browser:  Chrome, Firefox, Safari
Payment:  Card, PayPal, Crypto
Shipping: Standard, Express

# Constraints
IF [OS] = "Windows" THEN [Browser] <> "Safari";
[Payment] = "Crypto", [OS] = "macOS";
`;
