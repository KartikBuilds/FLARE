// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: payable deposits and an owner kill() that sends the balance out.
contract Killable {
    address payable public owner;
    constructor() { owner = payable(msg.sender); }
    function deposit() external payable {}
    function kill() external { require(msg.sender == owner); selfdestruct(owner); }
}
