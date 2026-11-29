// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract OneByOne {
    mapping(address => uint256) public owed;
    function add() external payable { owed[msg.sender] += msg.value; }
    function claim() external {
        uint256 a = owed[msg.sender];
        owed[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}("");
        require(ok);
    }
}
