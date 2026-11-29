// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: delegatecall router that cannot hold ETH (no payable entry).
contract Router {
    address immutable LIB;
    constructor(address l) { LIB = l; }
    function route(bytes calldata data) external {
        (bool ok, ) = LIB.delegatecall(data);
        require(ok);
    }
}
