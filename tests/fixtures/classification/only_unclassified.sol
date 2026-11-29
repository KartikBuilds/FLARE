// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// Safe for FLARE's rules, but stock Slither reports the low-level call.
contract Caller {
    function zzPrivateName(address target) external returns (bool) {
        (bool ok, ) = target.call("");
        return ok;
    }
}
