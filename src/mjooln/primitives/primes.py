import numpy as np


def primes_vectorized(n):
    """Vectorized Sieve of Eratosthenes"""
    # Create boolean array
    is_prime = np.ones(n + 1, dtype=bool)
    is_prime[:2] = False  # 0 and 1 are not prime

    # Only check up to sqrt(n)
    for i in range(2, int(np.sqrt(n)) + 1):
        if is_prime[i]:
            # Vectorized marking of multiples
            is_prime[i * i::i] = False

    return np.where(is_prime)[0]

n = 1000_000_000
primes = primes_vectorized(n)
print(primes)
print(len(primes))
frac = 100*len(primes) / n
print(f"{frac:.2f}")