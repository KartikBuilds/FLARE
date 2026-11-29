// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract CtorProxy {
    address public impl;
    constructor(address i) { impl = i; }
    receive() external payable {}
    function forward(bytes calldata d) external payable {
        (bool ok, ) = impl.delegatecall(d);
        require(ok);
    }
}
