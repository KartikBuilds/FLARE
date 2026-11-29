// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract Airdrop {
    address payable[] public members;
    function register() external payable { members.push(payable(msg.sender)); }
    function pay() external {
        uint256 each = address(this).balance / members.length;
        for (uint256 i = 0; i < members.length; i++) { members[i].transfer(each); }
    }
}
