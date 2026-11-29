// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract Replaceable {
    address public impl;
    address public admin = msg.sender;
    function setImpl(address i) external { require(msg.sender == admin); impl = i; }
    receive() external payable {}
    fallback() external payable {
        (bool ok, ) = impl.delegatecall(msg.data);
        require(ok);
    }
}
