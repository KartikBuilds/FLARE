// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: pull payments, each user withdraws their own credit, no loop.
contract PullPayments {
    mapping(address => uint256) public credits;
    function fund() external payable { credits[msg.sender] += msg.value; }
    function withdraw() external {
        uint256 a = credits[msg.sender];
        credits[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}("");
        require(ok);
    }
}
