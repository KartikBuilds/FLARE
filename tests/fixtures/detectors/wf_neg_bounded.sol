// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract Capped {
    address payable[] public list;
    function join() external payable { require(list.length < 5); list.push(payable(msg.sender)); }
    function pay() external {
        uint256 each = address(this).balance / list.length;
        for (uint256 i = 0; i < list.length; i++) { list[i].transfer(each); }
    }
}
