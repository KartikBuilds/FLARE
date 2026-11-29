// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract CanLeave {
    bool public frozen;
    mapping(address => uint256) public bal;
    function put() external payable { bal[msg.sender] += msg.value; }
    function out() external {
        require(!frozen);
        uint256 a = bal[msg.sender]; bal[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}(""); require(ok);
    }
    function freeze() external { frozen = true; }
    function thaw() external { frozen = false; }
}
