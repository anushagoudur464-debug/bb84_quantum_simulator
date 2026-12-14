"""Educational one-time-pad demonstration helpers."""

from __future__ import annotations


def text_to_bits(message: str) -> str:
    """Encode UTF-8 message bytes as a binary string."""
    if not message:
        raise ValueError("Enter a non-empty message to encrypt.")
    return "".join(f"{byte:08b}" for byte in message.encode("utf-8"))


def xor_binary(left: str, right: str) -> str:
    """XOR two equal-length binary strings."""
    if not left or len(left) != len(right):
        raise ValueError("The key must contain at least as many bits as the message.")
    if any(bit not in "01" for bit in left + right):
        raise ValueError("XOR inputs must contain only binary digits.")
    return "".join("1" if first != second else "0" for first, second in zip(left, right))


def encrypt_and_decrypt(message: str, key_bits: list[int]) -> tuple[str, str, str]:
    """Encrypt and recover a UTF-8 message using a one-use binary key prefix."""
    message_bits = text_to_bits(message)
    if len(key_bits) < len(message_bits):
        raise ValueError(
            f"Insufficient key: {len(key_bits)} bits available, "
            f"{len(message_bits)} required."
        )
    if any(bit not in (0, 1) for bit in key_bits):
        raise ValueError("Key material must contain only 0 and 1.")

    key = "".join(str(bit) for bit in key_bits[: len(message_bits)])
    ciphertext = xor_binary(message_bits, key)
    recovered_bits = xor_binary(ciphertext, key)
    recovered_bytes = bytes(
        int(recovered_bits[index : index + 8], 2)
        for index in range(0, len(recovered_bits), 8)
    )
    return message_bits, ciphertext, recovered_bytes.decode("utf-8")
