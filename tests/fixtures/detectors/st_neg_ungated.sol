// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract Ungated {
    enum Phase { Active, Retired }
    Phase public phase;
    mapping(address => uint256) public bal;
    function put() external payable { bal[msg.sender] += msg.value; }
    function out() external {
        uint256 a = bal[msg.sender]; bal[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}(""); require(ok);
    }
    function retire() external { phase = Phase.Retired; }
}
