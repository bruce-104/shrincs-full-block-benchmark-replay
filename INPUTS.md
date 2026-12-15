# Pinned inputs for native replay

No downloads are needed to reproduce the recorded tables (`bash replay.sh analysis`).

For `checks` or `measure`, create a directory named `input` next to `replay.sh`. Save each file under the name shown:

| Save as | Download |
|---|---|
| `input/core.tgz` | [SHRINCSnet fork: 52785a92f5cb](https://codeload.github.com/shrincsnet/bitcoin-dev/tar.gz/52785a92f5cbfa7af4be66354b151d7717b0b38f) |
| `input/v11.zip` | [Published native verifier release v.1.1](https://github.com/bruce-104/shrincs-p2mr-benchmark/releases/download/v.1.1/SHRINCS-native-verifier.zip) |
| `input/boost.deb` | [Debian Boost 1.83 headers for amd64](https://deb.debian.org/debian/pool/main/b/boost1.83/libboost1.83-dev_1.83.0-4.2_amd64.deb) |

Run `sha256sum -c INPUT-SHA256SUMS` before building. The replay script also checks all hashes and refuses mismatches. Do not substitute a newer version. These assets are obtained from their original distributors and retain their own licence terms.

This bundle covers the original **serial** results only. It includes neither the parallel follow-up nor unpublished optimisation code. The blocks have no value and are not valid on Bitcoin mainnet.
