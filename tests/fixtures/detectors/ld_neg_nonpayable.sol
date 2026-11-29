// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract NoEthRouter {
    address immutable T;
    constructor(address t) { T = t; }
    function go(bytes calldata d) external {
        (bool ok, ) = T.delegatecall(d);
        require(ok);
    }
}
