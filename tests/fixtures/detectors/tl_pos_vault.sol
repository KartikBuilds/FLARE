// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract StipendVault {
    mapping(address => uint256) public funds;
    function put() external payable { funds[msg.sender] += msg.value; }
    function take() external {
        uint256 a = funds[msg.sender];
        funds[msg.sender] = 0;
        payable(msg.sender).transfer(a);
    }
}
