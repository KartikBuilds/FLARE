// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract HasExit {
    address immutable T;
    constructor(address t) { T = t; }
    receive() external payable {}
    function go(bytes calldata d) external { (bool ok, ) = T.delegatecall(d); require(ok); }
    function out() external { (bool ok, ) = msg.sender.call{value: address(this).balance}(""); require(ok); }
}
