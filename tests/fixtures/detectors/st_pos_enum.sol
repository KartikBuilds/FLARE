// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract EnumLock {
    enum Phase { Active, Retired }
    Phase public phase;
    address public boss = msg.sender;
    mapping(address => uint256) public bal;
    function put() external payable { require(phase == Phase.Active); bal[msg.sender] += msg.value; }
    function out() external {
        require(phase == Phase.Active);
        uint256 a = bal[msg.sender]; bal[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}(""); require(ok);
    }
    function retire() external { require(msg.sender == boss); phase = Phase.Retired; }
}
