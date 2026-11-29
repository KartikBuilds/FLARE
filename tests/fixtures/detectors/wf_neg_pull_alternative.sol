// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract WithPull {
    address payable[] public people;
    mapping(address => uint256) public credit;
    function add() external payable { people.push(payable(msg.sender)); credit[msg.sender] += msg.value; }
    function payAll() external {
        for (uint256 i = 0; i < people.length; i++) { people[i].transfer(1); }
    }
    function claim() external {
        uint256 a = credit[msg.sender];
        credit[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}("");
        require(ok);
    }
}
